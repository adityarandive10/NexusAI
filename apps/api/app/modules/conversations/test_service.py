from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.modules.conversations.memory import ConversationHistory
from app.modules.conversations.schemas import SendMessageRequest
from app.modules.conversations.service import (
    ConversationGenerationError,
    ConversationService,
    ConversationTurnInProgressError,
)
from app.modules.rag.pipeline_schemas import RAGPipelineResult


@pytest.fixture
def setup_service():
    db = MagicMock()
    repository = MagicMock()
    memory = MagicMock()
    orchestrator = MagicMock()
    orchestrator.run = AsyncMock()

    service = ConversationService(
        db=db,
        repository=repository,
        memory_service=memory,
        rag_orchestrator=orchestrator,
    )

    organization_id = uuid4()
    workspace_id = uuid4()
    conversation_id = uuid4()

    repository.get_conversation.return_value = SimpleNamespace(
        id=conversation_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
    )

    history = ConversationHistory(messages=(), estimated_tokens=0)
    memory.load_history.return_value = history

    return SimpleNamespace(
        db=db,
        repository=repository,
        memory=memory,
        orchestrator=orchestrator,
        service=service,
        organization_id=organization_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        history=history,
    )


def make_message(role, content, sequence_number, status=None):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
        conversation_id=uuid4(),
        role=role,
        content=content,
        sequence_number=sequence_number,
        message_metadata={"status": status} if status else {},
        created_at=datetime.now(UTC),
    )


def make_pipeline_result():
    return RAGPipelineResult(
        answer="The document explains the policy.",
        sources=(),
        citation_ids=(),
        cited_sources=(),
        invalid_citation_ids=(),
        retrieval_count=2,
        history_messages_used=0,
        citations_valid=True,
        has_citations=False,
        is_fully_cited=False,
    )


@pytest.mark.asyncio
async def test_send_message_persists_user_and_assistant(setup_service):
    ctx = setup_service
    user_message = make_message("user", "Explain the policy", 0, "pending")
    assistant_message = make_message(
        "assistant",
        "The document explains the policy.",
        1,
    )

    ctx.db.scalar.side_effect = [
        None,  # No previous message during reservation.
        SimpleNamespace(id=ctx.conversation_id),  # Locked conversation.
        user_message,  # Latest message during finalization.
    ]
    ctx.repository.get_next_sequence_number.side_effect = [0, 1]
    ctx.repository.create_message.side_effect = [
        user_message,
        assistant_message,
    ]
    ctx.orchestrator.run.return_value = make_pipeline_result()

    response = await ctx.service.send_message(
        conversation_id=ctx.conversation_id,
        organization_id=ctx.organization_id,
        workspace_id=ctx.workspace_id,
        request=SendMessageRequest(content="Explain the policy"),
    )

    assert response.user_message.content == "Explain the policy"
    assert response.assistant_message.content == ("The document explains the policy.")
    assert response.retrieval_count == 2
    assert ctx.db.commit.call_count == 2

    ctx.orchestrator.run.assert_awaited_once()
    kwargs = ctx.orchestrator.run.await_args.kwargs
    assert kwargs["conversation_history"] is ctx.history
    assert kwargs["load_history"] is False


@pytest.mark.asyncio
async def test_send_message_rejects_existing_pending_turn(setup_service):
    ctx = setup_service
    pending_message = make_message("user", "Previous question", 0, "pending")
    ctx.db.scalar.return_value = pending_message
    ctx.repository.get_next_sequence_number.return_value = 1

    with pytest.raises(ConversationTurnInProgressError):
        await ctx.service.send_message(
            conversation_id=ctx.conversation_id,
            organization_id=ctx.organization_id,
            workspace_id=ctx.workspace_id,
            request=SendMessageRequest(content="Another question"),
        )

    ctx.repository.create_message.assert_not_called()
    ctx.orchestrator.run.assert_not_awaited()
    ctx.db.rollback.assert_called_once()


@pytest.mark.asyncio
async def test_generation_failure_preserves_user_message_as_failed(setup_service):
    ctx = setup_service
    user_message = make_message("user", "Explain the policy", 0, "pending")

    ctx.db.scalar.return_value = None
    ctx.repository.get_next_sequence_number.return_value = 0
    ctx.repository.create_message.return_value = user_message
    ctx.orchestrator.run.side_effect = RuntimeError("LLM unavailable")
    ctx.db.get.return_value = user_message

    with pytest.raises(ConversationGenerationError):
        await ctx.service.send_message(
            conversation_id=ctx.conversation_id,
            organization_id=ctx.organization_id,
            workspace_id=ctx.workspace_id,
            request=SendMessageRequest(content="Explain the policy"),
        )

    assert user_message.message_metadata == {"status": "failed"}
    ctx.db.commit.assert_called()
    ctx.db.rollback.assert_called()
