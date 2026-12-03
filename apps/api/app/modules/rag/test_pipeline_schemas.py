from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.rag.pipeline_schemas import (
    RAGPipelineRequest,
    RAGPipelineResult,
)


def make_request(**overrides):
    values = {
        "question": "What is the leave policy?",
        "organization_id": uuid4(),
        "workspace_id": uuid4(),
        "conversation_id": uuid4(),
    }
    values.update(overrides)
    return values


def test_pipeline_request_accepts_valid_input():
    request = RAGPipelineRequest(**make_request())

    assert request.question == "What is the leave policy?"
    assert request.top_k == 5
    assert request.min_similarity is None


def test_pipeline_request_normalizes_question():
    request = RAGPipelineRequest(**make_request(question="  What is the policy?  "))

    assert request.question == "What is the policy?"


def test_pipeline_request_rejects_empty_question():
    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(question="   "))


def test_pipeline_request_rejects_invalid_top_k():
    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(top_k=0))

    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(top_k=51))


def test_pipeline_request_rejects_boolean_top_k():
    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(top_k=True))


def test_pipeline_request_rejects_invalid_similarity():
    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(min_similarity=1.5))

    with pytest.raises(ValidationError):
        RAGPipelineRequest(**make_request(min_similarity=-0.1))


def test_pipeline_request_allows_missing_conversation():
    request = RAGPipelineRequest(**make_request(conversation_id=None))

    assert request.conversation_id is None


def test_pipeline_request_is_immutable():
    request = RAGPipelineRequest(**make_request())

    with pytest.raises(ValidationError):
        request.top_k = 10


def test_pipeline_result_accepts_empty_sources():
    result = RAGPipelineResult(
        answer="I don't have enough information.",
        sources=(),
        citation_ids=(),
        cited_sources=(),
        invalid_citation_ids=(),
        retrieval_count=0,
        history_messages_used=0,
        citations_valid=True,
        has_citations=False,
        is_fully_cited=False,
    )

    assert result.retrieval_count == 0
    assert result.has_citations is False


def test_pipeline_result_rejects_negative_counts():
    with pytest.raises(ValidationError):
        RAGPipelineResult(
            answer="Answer",
            sources=(),
            citation_ids=(),
            cited_sources=(),
            invalid_citation_ids=(),
            retrieval_count=-1,
            history_messages_used=0,
            citations_valid=True,
            has_citations=False,
        )
