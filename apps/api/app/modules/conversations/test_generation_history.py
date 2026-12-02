from app.modules.conversations.memory import (
    ConversationHistory,
    ConversationHistoryMessage,
)
from app.modules.rag.generation import RAGGenerationService


def test_generation_prompt_includes_conversation_history():
    history = ConversationHistory(
        messages=(
            ConversationHistoryMessage(
                role="user",
                content="What is the leave policy?",
            ),
            ConversationHistoryMessage(
                role="assistant",
                content="Let me check the documents.",
            ),
        ),
        estimated_tokens=15,
    )

    prompt = RAGGenerationService._build_prompt(
        question="What about sick leave?",
        context=type(
            "FakeContext",
            (),
            {"context_text": "[S1]\nContent:\nEmployees receive leave."},
        )(),
        conversation_history=history,
    )

    assert "What is the leave policy?" in prompt
    assert "Let me check the documents." in prompt
    assert "What about sick leave?" in prompt
    assert "RETRIEVED CONTEXT:" in prompt


def test_generation_prompt_supports_no_history():
    prompt = RAGGenerationService._build_prompt(
        question="What is the policy?",
        context=type(
            "FakeContext",
            (),
            {"context_text": "[S1]\nContent:\nPolicy details."},
        )(),
    )

    assert "No previous conversation." in prompt
    assert "What is the policy?" in prompt
