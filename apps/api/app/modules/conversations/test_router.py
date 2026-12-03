from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.modules.auth.dependencies import get_current_user
from app.modules.conversations.router import (
    get_conversation_service,
    workspace_viewer_dependency,
)


def make_conversation():
    now = datetime.now(UTC)

    return SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
        created_by=uuid4(),
        title="Test conversation",
        created_at=now,
        updated_at=now,
    )


def make_message(conversation_id):
    return SimpleNamespace(
        id=uuid4(),
        organization_id=uuid4(),
        workspace_id=uuid4(),
        conversation_id=conversation_id,
        role="user",
        content="Explain NexusAI",
        sequence_number=0,
        message_metadata={"status": "completed"},
        created_at=datetime.now(UTC),
    )


def setup_client(service):
    workspace_id = uuid4()
    organization_id = uuid4()
    user_id = uuid4()

    app.dependency_overrides[get_conversation_service] = lambda: service
    app.dependency_overrides[workspace_viewer_dependency] = lambda: SimpleNamespace(
        organization_id=organization_id
    )
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)

    return (
        TestClient(app),
        workspace_id,
        organization_id,
        user_id,
    )


def teardown_client():
    app.dependency_overrides.clear()


def test_create_conversation_endpoint():
    service = MagicMock()
    conversation = make_conversation()
    service.create_conversation.return_value = conversation

    client, workspace_id, organization_id, user_id = setup_client(service)

    try:
        response = client.post(
            f"/api/v1/workspaces/{workspace_id}/conversations",
            json={"title": "Test conversation"},
        )

        assert response.status_code == 201
        assert response.json()["title"] == "Test conversation"

        kwargs = service.create_conversation.call_args.kwargs
        assert kwargs["organization_id"] == organization_id
        assert kwargs["workspace_id"] == workspace_id
        assert kwargs["user_id"] == user_id
    finally:
        teardown_client()


def test_list_conversations_endpoint():
    service = MagicMock()
    conversation = make_conversation()

    service.list_conversations.return_value = SimpleNamespace(
        items=[conversation],
        total=1,
    )

    client, workspace_id, organization_id, _ = setup_client(service)

    try:
        response = client.get(
            f"/api/v1/workspaces/{workspace_id}/conversations?limit=10&offset=0"
        )

        assert response.status_code == 200
        assert response.json()["total"] == 1
        assert len(response.json()["items"]) == 1

        kwargs = service.list_conversations.call_args.kwargs
        assert kwargs["organization_id"] == organization_id
        assert kwargs["workspace_id"] == workspace_id
        assert kwargs["limit"] == 10
    finally:
        teardown_client()


def test_list_conversations_rejects_invalid_pagination():
    service = MagicMock()
    client, workspace_id, _, _ = setup_client(service)

    try:
        response = client.get(
            f"/api/v1/workspaces/{workspace_id}/conversations?limit=0"
        )

        assert response.status_code == 422
        service.list_conversations.assert_not_called()
    finally:
        teardown_client()


def test_get_messages_endpoint():
    service = MagicMock()
    conversation_id = uuid4()
    message = make_message(conversation_id)

    service.get_messages.return_value = SimpleNamespace(
        items=[
            {
                "id": message.id,
                "organization_id": message.organization_id,
                "workspace_id": message.workspace_id,
                "conversation_id": message.conversation_id,
                "role": message.role,
                "content": message.content,
                "sequence_number": message.sequence_number,
                "message_metadata": message.message_metadata,
                "created_at": message.created_at,
            }
        ],
        total=1,
    )

    client, workspace_id, organization_id, _ = setup_client(service)

    try:
        response = client.get(
            f"/api/v1/workspaces/{workspace_id}/conversations/"
            f"{conversation_id}/messages"
        )

        assert response.status_code == 200
        assert response.json()["total"] == 1
        assert response.json()["items"][0]["metadata"] == {"status": "completed"}

        kwargs = service.get_messages.call_args.kwargs
        assert kwargs["conversation_id"] == conversation_id
        assert kwargs["organization_id"] == organization_id
    finally:
        teardown_client()


def test_send_message_endpoint():
    service = MagicMock()
    conversation_id = uuid4()

    organization_id = uuid4()
    workspace_id = uuid4()

    message_data = {
        "id": str(uuid4()),
        "organization_id": str(organization_id),
        "workspace_id": str(workspace_id),
        "conversation_id": str(conversation_id),
        "role": "user",
        "content": "Explain NexusAI",
        "sequence_number": 0,
        "message_metadata": {"status": "completed"},
        "created_at": datetime.now(UTC).isoformat(),
    }

    assistant_data = {
        **message_data,
        "id": str(uuid4()),
        "role": "assistant",
        "content": "NexusAI is an enterprise AI platform.",
        "sequence_number": 1,
        "message_metadata": {},
    }

    service.send_message = AsyncMock(
        return_value={
            "user_message": message_data,
            "assistant_message": assistant_data,
            "citations": {
                "citation_ids": [],
                "cited_sources": [],
                "invalid_citation_ids": [],
                "citations_valid": True,
                "has_citations": False,
                "is_fully_cited": False,
            },
            "retrieval_count": 0,
            "history_messages_used": 0,
        }
    )

    client, workspace_id, actual_organization_id, _ = setup_client(service)

    try:
        response = client.post(
            f"/api/v1/workspaces/{workspace_id}/conversations/"
            f"{conversation_id}/messages",
            json={"content": "Explain NexusAI"},
        )

        assert response.status_code == 201
        assert response.json()["assistant_message"]["role"] == "assistant"

        kwargs = service.send_message.call_args.kwargs
        assert kwargs["conversation_id"] == conversation_id
        assert kwargs["organization_id"] == actual_organization_id
        assert kwargs["request"].content == "Explain NexusAI"
    finally:
        teardown_client()
