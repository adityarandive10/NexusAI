from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.dialects import postgresql

from app.core.config import EMBEDDING_DIMENSIONS
from app.db.session import get_db
from app.main import app
from app.models.document_chunk import DocumentChunk
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.embeddings.service import EmbeddingService
from app.modules.search import router as search_router
from app.modules.search.schemas import SemanticSearchRequest
from app.modules.search.service import search_workspace
from app.providers.embeddings.base import EmbeddingError, EmbeddingProvider


class QueryEmbeddingProvider(EmbeddingProvider):
    def __init__(self):
        self.texts = None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.texts = texts
        return [[1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1) for _ in texts]


class FailingEmbeddingService:
    async def embed_text(self, _text: str) -> list[float]:
        raise EmbeddingError("safe provider failure")


def make_chunk(*, content: str, index: int = 0) -> DocumentChunk:
    return DocumentChunk(
        id=uuid4(),
        document_id=uuid4(),
        chunk_index=index,
        content=content,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_search_ranks_results_and_uses_authorized_tenant_filters():
    organization_id = uuid4()
    workspace_id = uuid4()
    provider = QueryEmbeddingProvider()
    embedding_service = EmbeddingService(provider)
    db = MagicMock()
    chunk = make_chunk(content="Contract termination guidance")
    db.execute.return_value.all.return_value = [(chunk, "employment.pdf", 0.15)]

    response = await search_workspace(
        db,
        organization_id=organization_id,
        workspace_id=workspace_id,
        embedding_service=embedding_service,
        query="  terminate employment  ",
        top_k=3,
        min_similarity=0.8,
    )

    assert provider.texts == ["terminate employment"]
    assert response.query == "terminate employment"
    assert response.results[0].document_name == "employment.pdf"
    assert response.results[0].similarity_score == pytest.approx(0.85)
    assert response.results[0].cosine_distance == pytest.approx(0.15)

    statement = db.execute.call_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "documents.organization_id" in sql
    assert "documents.workspace_id" in sql
    assert "documents.status" in sql
    assert "document_chunks.embedding IS NOT NULL" in sql
    assert "<=>" in sql
    compiled_params = statement.compile(dialect=postgresql.dialect()).params
    assert 3 in compiled_params.values()
    assert any(
        isinstance(value, float) and value == pytest.approx(0.2)
        for value in compiled_params.values()
    )


@pytest.mark.asyncio
async def test_search_returns_no_results_without_changing_query_semantics():
    db = MagicMock()
    db.execute.return_value.all.return_value = []
    service = EmbeddingService(QueryEmbeddingProvider())

    response = await search_workspace(
        db,
        organization_id=uuid4(),
        workspace_id=uuid4(),
        embedding_service=service,
        query="No matching policy",
    )

    assert response.results == []


@pytest.mark.parametrize(
    "payload",
    [
        {"query": "   "},
        {"query": "valid", "top_k": 0},
        {"query": "valid", "top_k": 51},
        {"query": "valid", "top_k": True},
        {"query": "valid", "min_similarity": 1.1},
    ],
)
def test_search_request_rejects_invalid_query_and_limits(payload):
    with pytest.raises(ValueError):
        SemanticSearchRequest.model_validate(payload)


@pytest.fixture
def api_client(monkeypatch):
    db = MagicMock()
    db.scalar.return_value = SimpleNamespace(
        role="viewer",
        organization_id=uuid4(),
    )
    db.execute.return_value.all.return_value = []
    user = AuthenticatedUser(
        id=uuid4(),
        email="search-user@example.com",
        full_name="Search User",
        issuer="https://issuer.example.com/",
        subject="search-user",
    )
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db
    monkeypatch.setattr(
        search_router,
        "create_embedding_service",
        lambda: EmbeddingService(QueryEmbeddingProvider()),
    )
    with TestClient(app) as client:
        yield client, db
    app.dependency_overrides.clear()


def test_search_api_returns_workspace_scoped_results(api_client):
    client, db = api_client
    workspace_id = uuid4()

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/search",
        json={"query": "employment contract", "top_k": 4},
    )

    assert response.status_code == 200
    assert response.json() == {"query": "employment contract", "results": []}
    statement = db.execute.call_args.args[0]
    assert workspace_id in statement.compile().params.values()


def test_search_api_denies_unauthorized_workspace_before_embedding(
    monkeypatch,
):
    db = MagicMock()
    db.scalar.return_value = None
    user = AuthenticatedUser(
        id=uuid4(),
        email="search-user@example.com",
        full_name="Search User",
        issuer="https://issuer.example.com/",
        subject="search-user",
    )
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db
    monkeypatch.setattr(
        search_router,
        "create_embedding_service",
        lambda: pytest.fail("Embedding should not run for unauthorized workspace"),
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                f"/api/v1/workspaces/{uuid4()}/search",
                json={"query": "employment contract"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
