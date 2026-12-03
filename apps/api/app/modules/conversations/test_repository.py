from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.modules.conversations.repository import ConversationRepository


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture
def repository(db):
    return ConversationRepository(db)


def test_create_conversation(repository, db):
    organization_id = uuid4()
    workspace_id = uuid4()
    user_id = uuid4()

    conversation = repository.create_conversation(
        organization_id=organization_id,
        workspace_id=workspace_id,
        created_by=user_id,
        title="HR Discussion",
    )

    db.add.assert_called_once_with(conversation)
    db.flush.assert_called_once()
    db.refresh.assert_called_once_with(conversation)

    assert conversation.organization_id == organization_id
    assert conversation.workspace_id == workspace_id
    assert conversation.created_by == user_id
    assert conversation.title == "HR Discussion"


def test_get_conversation_uses_tenant_scope(repository, db):
    conversation_id = uuid4()
    organization_id = uuid4()
    workspace_id = uuid4()

    expected = SimpleNamespace(id=conversation_id)
    db.scalar.return_value = expected

    result = repository.get_conversation(
        conversation_id=conversation_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
    )

    assert result is expected
    db.scalar.assert_called_once()


def test_get_conversation_returns_none_when_not_found(repository, db):
    db.scalar.return_value = None

    result = repository.get_conversation(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert result is None


@pytest.mark.parametrize(
    ("limit", "offset", "message"),
    [
        (0, 0, "limit must be positive"),
        (-1, 0, "limit must be positive"),
        (10, -1, "offset cannot be negative"),
    ],
)
def test_list_conversations_rejects_invalid_pagination(
    repository,
    limit,
    offset,
    message,
):
    with pytest.raises(ValueError, match=message):
        repository.list_conversations(
            organization_id=uuid4(),
            workspace_id=uuid4(),
            limit=limit,
            offset=offset,
        )


def test_list_conversations_returns_items_and_total(repository, db):
    conversations = [SimpleNamespace(id=uuid4())]

    db.scalar.return_value = 1
    db.scalars.return_value.all.return_value = conversations

    items, total = repository.list_conversations(
        organization_id=uuid4(),
        workspace_id=uuid4(),
        limit=20,
        offset=0,
    )

    assert items == conversations
    assert total == 1
    db.scalar.assert_called_once()
    db.scalars.assert_called_once()


@pytest.mark.parametrize(
    ("limit", "offset", "message"),
    [
        (0, 0, "limit must be positive"),
        (-1, 0, "limit must be positive"),
        (10, -1, "offset cannot be negative"),
    ],
)
def test_get_messages_rejects_invalid_pagination(
    repository,
    limit,
    offset,
    message,
):
    with pytest.raises(ValueError, match=message):
        repository.get_messages(
            conversation_id=uuid4(),
            organization_id=uuid4(),
            workspace_id=uuid4(),
            limit=limit,
            offset=offset,
        )


def test_get_messages_returns_items_and_total(repository, db):
    messages = [SimpleNamespace(id=uuid4())]

    db.scalar.return_value = 1
    db.scalars.return_value.all.return_value = messages

    items, total = repository.get_messages(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert items == messages
    assert total == 1
    db.scalar.assert_called_once()
    db.scalars.assert_called_once()


@pytest.mark.parametrize(
    ("role", "content", "sequence_number", "message"),
    [
        ("invalid", "Hello", 0, "Invalid message role"),
        ("user", "   ", 0, "Message content cannot be empty"),
        ("user", "Hello", -1, "sequence_number cannot be negative"),
    ],
)
def test_create_message_rejects_invalid_input(
    repository,
    role,
    content,
    sequence_number,
    message,
):
    with pytest.raises(ValueError, match=message):
        repository.create_message(
            conversation_id=uuid4(),
            organization_id=uuid4(),
            workspace_id=uuid4(),
            role=role,
            content=content,
            sequence_number=sequence_number,
        )


def test_create_message_persists_message(repository, db):
    conversation_id = uuid4()
    organization_id = uuid4()
    workspace_id = uuid4()

    message = repository.create_message(
        conversation_id=conversation_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        role="user",
        content="Explain the leave policy.",
        sequence_number=0,
        message_metadata={"source": "chat"},
    )

    db.add.assert_called_once_with(message)
    db.flush.assert_called_once()
    db.refresh.assert_called_once_with(message)

    assert message.conversation_id == conversation_id
    assert message.organization_id == organization_id
    assert message.workspace_id == workspace_id
    assert message.role == "user"
    assert message.content == "Explain the leave policy."
    assert message.sequence_number == 0
    assert message.message_metadata == {"source": "chat"}


def test_get_next_sequence_number_returns_zero_for_empty_conversation(
    repository,
    db,
):
    db.scalar.side_effect = [
        SimpleNamespace(id=uuid4()),
        None,
    ]

    result = repository.get_next_sequence_number(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert result == 0
    assert db.scalar.call_count == 2


def test_get_next_sequence_number_increments_existing_maximum(
    repository,
    db,
):
    db.scalar.side_effect = [
        SimpleNamespace(id=uuid4()),
        5,
    ]

    result = repository.get_next_sequence_number(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
    )

    assert result == 6


def test_get_next_sequence_number_rejects_missing_conversation(
    repository,
    db,
):
    db.scalar.return_value = None

    with pytest.raises(ValueError, match="Conversation not found"):
        repository.get_next_sequence_number(
            conversation_id=uuid4(),
            organization_id=uuid4(),
            workspace_id=uuid4(),
        )

    db.scalar.assert_called_once()


def test_get_recent_messages_rejects_invalid_limit(repository):
    with pytest.raises(ValueError, match="limit must be positive"):
        repository.get_recent_messages(
            conversation_id=uuid4(),
            organization_id=uuid4(),
            workspace_id=uuid4(),
            limit=0,
        )


def test_get_recent_messages_returns_chronological_order(repository, db):
    oldest = SimpleNamespace(sequence_number=1)
    middle = SimpleNamespace(sequence_number=2)
    newest = SimpleNamespace(sequence_number=3)

    db.scalars.return_value.all.return_value = [
        newest,
        middle,
        oldest,
    ]

    result = repository.get_recent_messages(
        conversation_id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
        limit=3,
    )

    assert result == [oldest, middle, newest]
