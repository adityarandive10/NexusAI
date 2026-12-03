from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.modules.conversations.memory import (
    ConversationHistory,
    ConversationHistoryMessage,
)
from app.modules.rag import orchestrator as orchestrator_module
from app.modules.rag.citations import CitationValidationResult
from app.modules.rag.context import AssembledContext, ContextSource
from app.modules.rag.generation import GenerationResult
from app.modules.rag.orchestrator import RAGOrchestrator
from app.modules.rag.pipeline_errors import (
    RAGMemoryError,
    RAGPipelineCitationError,
    RAGPipelineGenerationError,
    RAGRetrievalError,
)
from app.modules.rag.pipeline_schemas import RAGPipelineRequest
from app.modules.search.schemas import SemanticSearchResult


@pytest.fixture
def identifiers():
    return {
        "organization_id": uuid4(),
        "workspace_id": uuid4(),
        "conversation_id": uuid4(),
        "chunk_id": uuid4(),
        "document_id": uuid4(),
    }


@pytest.fixture
def request_data(identifiers):
    return RAGPipelineRequest(
        question="What is NexusAI?",
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        conversation_id=identifiers["conversation_id"],
        top_k=5,
    )


@pytest.fixture
def pipeline_components():
    db = MagicMock()
    embedding_service = MagicMock()
    memory_service = MagicMock()
    context_assembler = MagicMock()
    generation_service = MagicMock()
    generation_service.generate = AsyncMock()
    citation_validator = MagicMock()

    orchestrator = RAGOrchestrator(
        db=db,
        embedding_service=embedding_service,
        memory_service=memory_service,
        context_assembler=context_assembler,
        generation_service=generation_service,
        citation_validator=citation_validator,
    )

    return {
        "orchestrator": orchestrator,
        "db": db,
        "embedding_service": embedding_service,
        "memory_service": memory_service,
        "context_assembler": context_assembler,
        "generation_service": generation_service,
        "citation_validator": citation_validator,
    }


@pytest.fixture
def sample_source(identifiers):
    return ContextSource(
        citation_id="S1",
        chunk_id=identifiers["chunk_id"],
        document_id=identifiers["document_id"],
        document_name="architecture.md",
        chunk_index=0,
        content="NexusAI is an enterprise AI platform.",
        similarity_score=0.95,
    )


@pytest.fixture
def sample_context(sample_source):
    return AssembledContext(
        context_text=(
            "[S1]\n"
            "Document: architecture.md\n"
            "Content:\n"
            "NexusAI is an enterprise AI platform."
        ),
        sources=(sample_source,),
        total_chunks=1,
        estimated_tokens=20,
    )


@pytest.fixture
def sample_history():
    return ConversationHistory(
        messages=(
            ConversationHistoryMessage(
                role="user",
                content="Tell me about NexusAI.",
            ),
            ConversationHistoryMessage(
                role="assistant",
                content="NexusAI is an enterprise AI platform.",
            ),
        ),
        estimated_tokens=20,
    )


@pytest.fixture
def sample_search_result(identifiers):
    return SemanticSearchResult(
        chunk_id=identifiers["chunk_id"],
        document_id=identifiers["document_id"],
        document_name="architecture.md",
        chunk_index=0,
        content="NexusAI is an enterprise AI platform.",
        similarity_score=0.95,
        cosine_distance=0.05,
        created_at=__import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ),
    )


@pytest.mark.asyncio
async def test_run_success(
    monkeypatch,
    request_data,
    identifiers,
    pipeline_components,
    sample_context,
    sample_history,
    sample_source,
    sample_search_result,
):
    components = pipeline_components
    orchestrator = components["orchestrator"]

    components["memory_service"].load_history.return_value = sample_history
    components["context_assembler"].assemble.return_value = sample_context
    components["generation_service"].generate.return_value = GenerationResult(
        answer="NexusAI is an enterprise AI platform [S1].",
        sources=(sample_source,),
    )
    components["citation_validator"].validate.return_value = CitationValidationResult(
        extracted_citation_ids=("S1",),
        cited_sources=(sample_source,),
        invalid_citation_ids=(),
    )

    search_mock = AsyncMock(
        return_value=SimpleNamespace(results=[sample_search_result])
    )
    monkeypatch.setattr(orchestrator_module, "search_workspace", search_mock)

    result = await orchestrator.run(request_data)

    assert result.answer == "NexusAI is an enterprise AI platform [S1]."
    assert result.retrieval_count == 1
    assert result.history_messages_used == 2
    assert result.citations_valid is True
    assert result.has_citations is True
    assert result.is_fully_cited is True
    assert result.citation_ids == ("S1",)
    assert result.sources == (sample_source,)

    components["memory_service"].load_history.assert_called_once_with(
        conversation_id=identifiers["conversation_id"],
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
    )

    search_mock.assert_awaited_once_with(
        components["db"],
        organization_id=identifiers["organization_id"],
        workspace_id=identifiers["workspace_id"],
        embedding_service=components["embedding_service"],
        query="What is NexusAI?",
        top_k=5,
        min_similarity=None,
    )

    components["context_assembler"].assemble.assert_called_once_with(
        [sample_search_result]
    )

    components["generation_service"].generate.assert_awaited_once_with(
        question="What is NexusAI?",
        context=sample_context,
        conversation_history=sample_history,
    )


@pytest.mark.asyncio
async def test_run_without_conversation(
    monkeypatch,
    request_data,
    pipeline_components,
    sample_context,
    sample_source,
    sample_search_result,
):
    components = pipeline_components
    orchestrator = components["orchestrator"]

    request_without_conversation = request_data.model_copy(
        update={"conversation_id": None}
    )

    components["context_assembler"].assemble.return_value = sample_context
    components["generation_service"].generate.return_value = GenerationResult(
        answer="Answer [S1].",
        sources=(sample_source,),
    )
    components["citation_validator"].validate.return_value = CitationValidationResult(
        extracted_citation_ids=("S1",),
        cited_sources=(sample_source,),
        invalid_citation_ids=(),
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(return_value=SimpleNamespace(results=[sample_search_result])),
    )

    result = await orchestrator.run(request_without_conversation)

    components["memory_service"].load_history.assert_not_called()
    assert result.history_messages_used == 0
    assert result.answer == "Answer [S1]."


@pytest.mark.asyncio
async def test_run_with_empty_retrieval(
    monkeypatch,
    request_data,
    pipeline_components,
):
    components = pipeline_components
    orchestrator = components["orchestrator"]

    empty_context = AssembledContext(
        context_text="",
        sources=(),
        total_chunks=0,
        estimated_tokens=0,
    )

    components["context_assembler"].assemble.return_value = empty_context
    components["generation_service"].generate.return_value = GenerationResult(
        answer="I don't have enough information.",
        sources=(),
    )
    components["citation_validator"].validate.return_value = CitationValidationResult(
        extracted_citation_ids=(),
        cited_sources=(),
        invalid_citation_ids=(),
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(return_value=SimpleNamespace(results=[])),
    )

    result = await orchestrator.run(request_data)

    assert result.retrieval_count == 0
    assert result.sources == ()
    assert result.citation_ids == ()
    assert result.citations_valid is True
    assert result.has_citations is False
    assert result.is_fully_cited is False


@pytest.mark.asyncio
async def test_run_reports_invalid_citations(
    monkeypatch,
    request_data,
    pipeline_components,
    sample_context,
    sample_source,
):
    components = pipeline_components
    orchestrator = components["orchestrator"]

    components["memory_service"].load_history.return_value = ConversationHistory(
        messages=(),
        estimated_tokens=0,
    )
    components["context_assembler"].assemble.return_value = sample_context
    components["generation_service"].generate.return_value = GenerationResult(
        answer="This answer uses an unknown source [S99].",
        sources=(sample_source,),
    )
    components["citation_validator"].validate.return_value = CitationValidationResult(
        extracted_citation_ids=("S99",),
        cited_sources=(),
        invalid_citation_ids=("S99",),
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(return_value=SimpleNamespace(results=[])),
    )

    result = await orchestrator.run(request_data)

    assert result.citations_valid is False
    assert result.is_fully_cited is False
    assert result.invalid_citation_ids == ("S99",)
    assert result.has_citations is True


@pytest.mark.asyncio
async def test_memory_failure_is_wrapped(
    request_data,
    pipeline_components,
):
    components = pipeline_components
    components["memory_service"].load_history.side_effect = RuntimeError(
        "database failure"
    )

    with pytest.raises(RAGMemoryError) as exc_info:
        await components["orchestrator"].run(request_data)

    assert isinstance(exc_info.value.__cause__, RuntimeError)


@pytest.mark.asyncio
async def test_retrieval_failure_is_wrapped(
    monkeypatch,
    request_data,
    pipeline_components,
):
    components = pipeline_components
    components["memory_service"].load_history.return_value = ConversationHistory(
        messages=(),
        estimated_tokens=0,
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(side_effect=RuntimeError("embedding failure")),
    )

    with pytest.raises(RAGRetrievalError):
        await components["orchestrator"].run(request_data)


@pytest.mark.asyncio
async def test_generation_failure_is_wrapped(
    monkeypatch,
    request_data,
    pipeline_components,
    sample_context,
):
    components = pipeline_components
    components["memory_service"].load_history.return_value = ConversationHistory(
        messages=(),
        estimated_tokens=0,
    )
    components["context_assembler"].assemble.return_value = sample_context
    components["generation_service"].generate.side_effect = RuntimeError(
        "provider failure"
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(return_value=SimpleNamespace(results=[])),
    )

    with pytest.raises(RAGPipelineGenerationError):
        await components["orchestrator"].run(request_data)


@pytest.mark.asyncio
async def test_citation_failure_is_wrapped(
    monkeypatch,
    request_data,
    pipeline_components,
    sample_context,
    sample_source,
):
    components = pipeline_components
    components["memory_service"].load_history.return_value = ConversationHistory(
        messages=(),
        estimated_tokens=0,
    )
    components["context_assembler"].assemble.return_value = sample_context
    components["generation_service"].generate.return_value = GenerationResult(
        answer="Answer [S1].",
        sources=(sample_source,),
    )
    components["citation_validator"].validate.side_effect = RuntimeError(
        "validation failure"
    )

    monkeypatch.setattr(
        orchestrator_module,
        "search_workspace",
        AsyncMock(return_value=SimpleNamespace(results=[])),
    )

    with pytest.raises(RAGPipelineCitationError):
        await components["orchestrator"].run(request_data)
