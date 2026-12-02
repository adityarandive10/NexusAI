from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.modules.conversations.memory import ConversationMemoryService


class FakeConversationRepository:
    def __init__(self, messages):
        self.messages = messages
        self.received_arguments = None

    def get_recent_messages(self, **kwargs):
        self.received_arguments = kwargs
        return self.messages[: kwargs["limit"]]


def make_message(role, content, sequence_number=0):
    return SimpleNamespace(
        role=role,
        content=content,
        sequence_number=sequence_number,
    )


def test_load_history_returns_messages_in_chronological_order():
    repository = FakeConversationRepository(
        [
            make_message("user", "Hello", 1),
            make_message("assistant", "Hi there", 2),
            make_message("user", "How are you?", 3),
        ]
    )
    service = ConversationMemoryService(repository)

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert [message.role for message in history.messages] == [
        "user",
        "assistant",
        "user",
    ]
    assert [message.content for message in history.messages] == [
        "Hello",
        "Hi there",
        "How are you?",
    ]


def test_load_history_uses_tenant_scope():
    repository = FakeConversationRepository([])
    service = ConversationMemoryService(repository)

    conversation_id = uuid4()
    organization_id = uuid4()
    workspace_id = uuid4()

    service.load_history(
        conversation_id=conversation_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
    )

    assert repository.received_arguments == {
        "conversation_id": conversation_id,
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "limit": 30,
    }


def test_load_history_excludes_system_messages():
    repository = FakeConversationRepository(
        [
            make_message("system", "Internal instructions"),
            make_message("user", "Hello"),
            make_message("assistant", "Hi"),
        ]
    )
    service = ConversationMemoryService(repository)

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert [message.role for message in history.messages] == [
        "user",
        "assistant",
    ]


def test_load_history_strips_whitespace_and_ignores_empty_messages():
    repository = FakeConversationRepository(
        [
            make_message("user", "   "),
            make_message("assistant", "  Hello there  "),
        ]
    )
    service = ConversationMemoryService(repository)

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert len(history.messages) == 1
    assert history.messages[0].content == "Hello there"


def test_load_history_respects_token_budget():
    repository = FakeConversationRepository(
        [
            make_message("user", "A" * 20),
            make_message("assistant", "B" * 20),
            make_message("user", "C" * 20),
        ]
    )
    service = ConversationMemoryService(
        repository,
        max_history_tokens=10,
    )

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert len(history.messages) == 2
    assert [message.content for message in history.messages] == [
        "B" * 20,
        "C" * 20,
    ]
    assert history.estimated_tokens == 10


def test_load_history_does_not_skip_newer_oversized_message():
    repository = FakeConversationRepository(
        [
            make_message("user", "Older message"),
            make_message("assistant", "X" * 100),
        ]
    )
    service = ConversationMemoryService(
        repository,
        max_history_tokens=5,
    )

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert history.is_empty


def test_load_history_respects_message_limit():
    repository = FakeConversationRepository(
        [
            make_message("user", "One"),
            make_message("assistant", "Two"),
            make_message("user", "Three"),
        ]
    )
    service = ConversationMemoryService(
        repository,
        max_history_messages=2,
    )

    history = service.load_history(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert [message.content for message in history.messages] == [
        "One",
        "Two",
    ]
    assert repository.received_arguments["limit"] == 2


def test_invalid_token_budget_is_rejected():
    with pytest.raises(ValueError, match="max_history_tokens"):
        ConversationMemoryService(
            FakeConversationRepository([]),
            max_history_tokens=0,
        )


def test_invalid_message_limit_is_rejected():
    with pytest.raises(ValueError, match="max_history_messages"):
        ConversationMemoryService(
            FakeConversationRepository([]),
            max_history_messages=0,
        )


def test_token_estimation():
    assert ConversationMemoryService.estimate_tokens("") == 0
    assert ConversationMemoryService.estimate_tokens("1234") == 1
    assert ConversationMemoryService.estimate_tokens("12345") == 2
