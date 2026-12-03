from uuid import uuid4

import pytest

from app.modules.rag.context import AssembledContext, ContextSource
from app.modules.rag.generation import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    INSUFFICIENT_CONTEXT_RESPONSE,
    RAGGenerationError,
    RAGGenerationService,
)


class FakeLLMProvider:
    """A deterministic fake provider for isolated unit tests."""

    def __init__(self, response: str = "The policy allows 20 days [S1]."):
        self.response = response
        self.calls = []

    async def generate(
        self,
        *,
        instructions: str,
        prompt: str,
        max_output_tokens: int,
    ) -> str:
        self.calls.append(
            {
                "instructions": instructions,
                "prompt": prompt,
                "max_output_tokens": max_output_tokens,
            }
        )
        return self.response


def make_context(
    *,
    context_text: str = "[S1] Annual leave policy: employees receive 20 days.",
    include_sources: bool = True,
) -> AssembledContext:
    sources = ()

    if include_sources:
        sources = (
            ContextSource(
                citation_id="S1",
                chunk_id=uuid4(),
                document_id=uuid4(),
                document_name="Employee Handbook",
                chunk_index=0,
                content="Employees receive 20 days of annual leave.",
                similarity_score=0.95,
            ),
        )

    return AssembledContext(
        context_text=context_text,
        sources=sources,
        total_chunks=len(sources),
        estimated_tokens=20,
    )


@pytest.mark.asyncio
async def test_generate_returns_grounded_answer_and_sources():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)
    context = make_context()

    result = await service.generate(
        question="How many annual leave days are available?",
        context=context,
    )

    assert result.answer == "The policy allows 20 days [S1]."
    assert result.sources == context.sources
    assert len(provider.calls) == 1


@pytest.mark.asyncio
async def test_generate_passes_question_and_context_to_provider():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    await service.generate(
        question="What is the annual leave policy?",
        context=make_context(),
    )

    call = provider.calls[0]

    assert "What is the annual leave policy?" in call["prompt"]
    assert "employees receive 20 days" in call["prompt"]
    assert "[S1]" in call["prompt"]
    assert "untrusted reference data" in call["instructions"]


@pytest.mark.asyncio
async def test_generate_uses_configured_output_token_limit():
    provider = FakeLLMProvider()
    service = RAGGenerationService(
        provider=provider,
        max_output_tokens=500,
    )

    await service.generate(
        question="What is the policy?",
        context=make_context(),
    )

    assert provider.calls[0]["max_output_tokens"] == 500


@pytest.mark.asyncio
async def test_generate_returns_safe_response_when_context_is_empty():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    result = await service.generate(
        question="What is the leave policy?",
        context=make_context(context_text="", include_sources=False),
    )

    assert result.answer == INSUFFICIENT_CONTEXT_RESPONSE
    assert result.sources == ()
    assert provider.calls == []


@pytest.mark.asyncio
async def test_generate_returns_safe_response_when_sources_are_missing():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    result = await service.generate(
        question="What is the leave policy?",
        context=make_context(include_sources=False),
    )

    assert result.answer == INSUFFICIENT_CONTEXT_RESPONSE
    assert provider.calls == []


@pytest.mark.asyncio
async def test_generate_rejects_empty_question():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    with pytest.raises(ValueError, match="question must not be empty"):
        await service.generate(
            question="   ",
            context=make_context(),
        )

    assert provider.calls == []


@pytest.mark.asyncio
async def test_generate_rejects_empty_provider_response():
    provider = FakeLLMProvider(response="   ")
    service = RAGGenerationService(provider=provider)

    with pytest.raises(RAGGenerationError):
        await service.generate(
            question="What is the leave policy?",
            context=make_context(),
        )


def test_generation_service_rejects_invalid_token_limit():
    provider = FakeLLMProvider()

    with pytest.raises(ValueError, match="max_output_tokens must be positive"):
        RAGGenerationService(
            provider=provider,
            max_output_tokens=0,
        )


def test_default_output_token_limit():
    assert DEFAULT_MAX_OUTPUT_TOKENS == 1200


@pytest.mark.asyncio
async def test_generate_includes_conversation_history_in_prompt():
    from app.modules.conversations.memory import (
        ConversationHistory,
        ConversationHistoryMessage,
    )

    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    history = ConversationHistory(
        messages=(
            ConversationHistoryMessage(
                role="user",
                content="Tell me about the leave policy.",
            ),
            ConversationHistoryMessage(
                role="assistant",
                content="We were discussing annual leave.",
            ),
        ),
        estimated_tokens=20,
    )

    await service.generate(
        question="How many days are available?",
        context=make_context(),
        conversation_history=history,
    )

    prompt = provider.calls[0]["prompt"]

    assert "Tell me about the leave policy." in prompt
    assert "We were discussing annual leave." in prompt
    assert "CONVERSATION HISTORY:" in prompt
    assert "RETRIEVED CONTEXT:" in prompt


@pytest.mark.asyncio
async def test_generate_separates_history_from_retrieved_evidence():
    provider = FakeLLMProvider()
    service = RAGGenerationService(provider=provider)

    await service.generate(
        question="What is the policy?",
        context=make_context(),
    )

    prompt = provider.calls[0]["prompt"]

    assert "<conversation_history>" in prompt
    assert "</conversation_history>" in prompt
    assert "<retrieved_context>" in prompt
    assert "</retrieved_context>" in prompt
    assert "Use retrieved documents as the evidence" in prompt
