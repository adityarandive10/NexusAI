import pytest
from pgvector.sqlalchemy import Vector
from pydantic import ValidationError
from sqlalchemy import ForeignKeyConstraint, select
from sqlalchemy.dialects import postgresql

from app.core.config import EMBEDDING_DIMENSIONS, Settings
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.modules.embeddings.service import EmbeddingService
from app.providers.embeddings.base import EmbeddingProvider, EmbeddingProviderError


class IncorrectDimensionProvider(EmbeddingProvider):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2] for _ in texts]


def test_embedding_dimensions_match_the_supported_schema():
    settings = Settings(_env_file=None)

    assert settings.embedding_dimensions == EMBEDDING_DIMENSIONS == 1536


def test_unsupported_embedding_dimensions_fail_configuration():
    with pytest.raises(ValidationError, match="must match the database vector schema"):
        Settings(_env_file=None, embedding_dimensions=3)


def test_document_chunk_embedding_column_uses_configured_dimension():
    embedding_column = DocumentChunk.__table__.c.embedding

    assert isinstance(embedding_column.type, Vector)
    assert embedding_column.type.dim == EMBEDDING_DIMENSIONS
    assert embedding_column.nullable is True


def test_document_chunk_vector_supports_cosine_similarity_queries():
    query = select(DocumentChunk.id).order_by(
        DocumentChunk.embedding.cosine_distance([0.0] * EMBEDDING_DIMENSIONS)
    )
    compiled = str(query.compile(dialect=postgresql.dialect()))

    assert "<=>" in compiled


@pytest.mark.asyncio
async def test_embedding_service_rejects_vectors_with_wrong_dimension():
    service = EmbeddingService(IncorrectDimensionProvider())

    with pytest.raises(EmbeddingProviderError, match="invalid vector"):
        await service.embed_text("A document chunk")


def test_document_chunks_remain_tenant_scoped_through_the_document():
    workspace_constraint = next(
        constraint
        for constraint in Document.__table__.constraints
        if isinstance(constraint, ForeignKeyConstraint)
        and constraint.name == "fk_documents_workspace_tenant"
    )

    assert [element.target_fullname for element in workspace_constraint.elements] == [
        "workspaces.organization_id",
        "workspaces.id",
    ]
    document_fk = next(iter(DocumentChunk.__table__.c.document_id.foreign_keys))
    assert document_fk.target_fullname == "documents.id"
