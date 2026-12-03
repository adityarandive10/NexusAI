from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.modules.search.service import search_workspace


@pytest.fixture
def identifiers():
    return {
        "organization_id": uuid4(),
        "workspace_id": uuid4(),
        "document_id": uuid4(),
        "chunk_id": uuid4(),
    }


@pytest.fixture
def embedding_service():
    service = MagicMock()
    service.embed_text = AsyncMock(return_value=[0.1, 0.2, 0.3])
    return service


def make_row(identifiers, distance=0.1):
    chunk = SimpleNamespace(
        id=identifiers["chunk_id"],
        document_id=identifiers["document_id"],
        chunk_index=0,
        content="NexusAI is an enterprise AI platform.",
        created_at=datetime.now(UTC),
    )
    return chunk, "architecture.md", distance


@pytest.mark.asyncio
async def test_search_normalizes_query_and_maps_results(
    identifiers,
    embedding_service,
):
    db = MagicMock()
    db.execute.return_value.all.return_value = [make_row(identifiers, distance=0.1)]

    result = await search_workspace(
        db,
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=embedding_service,
        query="  What is NexusAI?  ",
    )

    embedding_service.embed_text.assert_awaited_once_with("What is NexusAI?")

    assert result.query == "What is NexusAI?"
    assert len(result.results) == 1
    assert result.results[0].document_name == "architecture.md"
    assert result.results[0].similarity_score == pytest.approx(0.9)
    assert result.results[0].cosine_distance == pytest.approx(0.1)


@pytest.mark.asyncio
async def test_search_query_enforces_tenant_and_document_filters(
    identifiers,
    embedding_service,
):
    db = MagicMock()
    db.execute.return_value.all.return_value = []

    await search_workspace(
        db,
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=embedding_service,
        query="NexusAI",
        top_k=7,
    )

    statement = db.execute.call_args.args[0]
    sql = str(statement)
    params = statement.compile().params

    assert "organization_id" in sql
    assert "workspace_id" in sql
    assert "status" in sql
    assert "IS NOT NULL" in sql.upper()

    assert identifiers["organization_id"] in params.values()
    assert identifiers["workspace_id"] in params.values()
    assert "completed" in params.values()
    assert 7 in params.values()


@pytest.mark.asyncio
async def test_search_applies_minimum_similarity_filter(
    identifiers,
    embedding_service,
):
    db = MagicMock()
    db.execute.return_value.all.return_value = []

    await search_workspace(
        db,
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=embedding_service,
        query="NexusAI",
        min_similarity=0.75,
    )

    statement = db.execute.call_args.args[0]
    params = statement.compile().params

    assert 0.25 in params.values()


@pytest.mark.asyncio
async def test_search_returns_empty_results_when_no_chunks_match(
    identifiers,
    embedding_service,
):
    db = MagicMock()
    db.execute.return_value.all.return_value = []

    result = await search_workspace(
        db,
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=embedding_service,
        query="Unknown topic",
    )

    assert result.query == "Unknown topic"
    assert result.results == []


@pytest.mark.asyncio
async def test_search_excludes_non_finite_distances(
    identifiers,
    embedding_service,
):
    db = MagicMock()
    db.execute.return_value.all.return_value = [
        make_row(identifiers, distance=0.1),
        make_row(identifiers, distance=float("nan")),
        make_row(identifiers, distance=float("inf")),
    ]

    result = await search_workspace(
        db,
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=embedding_service,
        query="NexusAI",
    )

    assert len(result.results) == 1
    assert result.results[0].similarity_score == pytest.approx(0.9)
