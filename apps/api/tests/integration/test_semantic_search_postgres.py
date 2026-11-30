import asyncio
import os
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.config import EMBEDDING_DIMENSIONS, get_settings
from app.db.session import get_engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.modules.search.service import search_workspace

pytestmark = pytest.mark.skipif(
    os.getenv("NEXUSAI_RUN_POSTGRES_INTEGRATION") != "1",
    reason="Set NEXUSAI_RUN_POSTGRES_INTEGRATION=1 to use PostgreSQL",
)


class FixedQueryEmbeddingService:
    async def embed_text(self, _query: str) -> list[float]:
        return [1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1)


def add_document(
    session: Session,
    *,
    organization_id,
    workspace_id,
    user_id,
    filename: str,
    embedding: list[float],
) -> DocumentChunk:
    document = Document(
        organization_id=organization_id,
        workspace_id=workspace_id,
        uploaded_by=user_id,
        original_filename=filename,
        file_extension=".txt",
        content_type="text/plain",
        size_bytes=1,
        storage_key=f"integration/{uuid4()}.txt",
        status="completed",
    )
    session.add(document)
    session.flush()
    chunk = DocumentChunk(
        document_id=document.id,
        chunk_index=0,
        content=f"Content for {filename}",
        embedding=embedding,
    )
    session.add(chunk)
    session.flush()
    return chunk


def test_postgres_vector_search_ranks_and_isolates_workspace_data():
    engine = get_engine()
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    try:
        authorized_organization = Organization(
            name="Integration organization",
            slug=f"integration-{uuid4()}",
            is_active=True,
        )
        other_organization = Organization(
            name="Other integration organization",
            slug=f"integration-{uuid4()}",
            is_active=True,
        )
        user = User(
            email=f"integration-{uuid4()}@example.test",
            full_name="Integration user",
            is_active=True,
        )
        session.add_all([authorized_organization, other_organization, user])
        session.flush()

        authorized_workspace = Workspace(
            organization_id=authorized_organization.id,
            name="Authorized workspace",
            slug=f"authorized-{uuid4()}",
            is_active=True,
        )
        sibling_workspace = Workspace(
            organization_id=authorized_organization.id,
            name="Sibling workspace",
            slug=f"sibling-{uuid4()}",
            is_active=True,
        )
        foreign_workspace = Workspace(
            organization_id=other_organization.id,
            name="Foreign workspace",
            slug=f"foreign-{uuid4()}",
            is_active=True,
        )
        session.add_all([authorized_workspace, sibling_workspace, foreign_workspace])
        session.flush()

        membership = Membership(
            organization_id=authorized_organization.id,
            user_id=user.id,
            role="owner",
            is_active=True,
        )
        session.add(membership)
        session.flush()
        session.add(
            WorkspaceMembership(
                organization_id=authorized_organization.id,
                workspace_id=authorized_workspace.id,
                membership_id=membership.id,
                role="viewer",
                is_active=True,
            )
        )

        aligned = [1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1)
        orthogonal = [0.0, 1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 2)
        expected_chunk = add_document(
            session,
            organization_id=authorized_organization.id,
            workspace_id=authorized_workspace.id,
            user_id=user.id,
            filename="authorized.txt",
            embedding=aligned,
        )
        add_document(
            session,
            organization_id=authorized_organization.id,
            workspace_id=authorized_workspace.id,
            user_id=user.id,
            filename="orthogonal.txt",
            embedding=orthogonal,
        )
        add_document(
            session,
            organization_id=authorized_organization.id,
            workspace_id=sibling_workspace.id,
            user_id=user.id,
            filename="sibling.txt",
            embedding=aligned,
        )
        add_document(
            session,
            organization_id=other_organization.id,
            workspace_id=foreign_workspace.id,
            user_id=user.id,
            filename="foreign.txt",
            embedding=aligned,
        )
        session.flush()

        response = asyncio.run(
            search_workspace(
                session,
                organization_id=authorized_organization.id,
                workspace_id=authorized_workspace.id,
                embedding_service=FixedQueryEmbeddingService(),
                query="authorized semantic query",
                top_k=10,
                min_similarity=0.8,
            )
        )

        assert [result.chunk_id for result in response.results] == [expected_chunk.id]
        assert response.results[0].similarity_score == pytest.approx(1.0)
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def test_configured_database_is_postgresql():
    assert get_settings().database_url.startswith("postgresql")
