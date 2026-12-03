from uuid import UUID, uuid4

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message


class ConversationRepository:
    """Tenant-scoped database access for conversations and messages."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_conversation(
        self,
        *,
        organization_id: UUID,
        workspace_id: UUID,
        created_by: UUID,
        title: str = "New conversation",
    ) -> Conversation:
        """Create a conversation without committing the transaction."""

        conversation = Conversation(
            id=uuid4(),
            organization_id=organization_id,
            workspace_id=workspace_id,
            created_by=created_by,
            title=title,
        )

        self.db.add(conversation)
        self.db.flush()
        self.db.refresh(conversation)

        return conversation

    def get_conversation(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
    ) -> Conversation | None:
        """Retrieve a conversation within its organization and workspace."""

        statement = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.organization_id == organization_id,
            Conversation.workspace_id == workspace_id,
        )

        return self.db.scalar(statement)

    def list_conversations(
        self,
        *,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Conversation], int]:
        """Return paginated conversations belonging to a workspace."""

        if limit <= 0:
            raise ValueError("limit must be positive")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        filters = (
            Conversation.organization_id == organization_id,
            Conversation.workspace_id == workspace_id,
        )

        total = self.db.scalar(select(func.count(Conversation.id)).where(*filters)) or 0

        conversations = self.db.scalars(
            select(Conversation)
            .where(*filters)
            .order_by(
                Conversation.updated_at.desc(),
                Conversation.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()

        return list(conversations), total

    def get_messages(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Message], int]:
        """Retrieve paginated messages in chronological order."""

        if limit <= 0:
            raise ValueError("limit must be positive")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        filters = (
            Message.conversation_id == conversation_id,
            Message.organization_id == organization_id,
            Message.workspace_id == workspace_id,
        )

        total = self.db.scalar(select(func.count(Message.id)).where(*filters)) or 0

        messages = self.db.scalars(
            select(Message)
            .join(
                Conversation,
                and_(
                    Message.conversation_id == Conversation.id,
                    Message.organization_id == Conversation.organization_id,
                    Message.workspace_id == Conversation.workspace_id,
                ),
            )
            .where(
                *filters,
                Conversation.organization_id == organization_id,
                Conversation.workspace_id == workspace_id,
            )
            .order_by(Message.sequence_number.asc())
            .limit(limit)
            .offset(offset)
        ).all()

        return list(messages), total

    def get_next_sequence_number(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
    ) -> int:
        """Lock the conversation and calculate its next message sequence."""

        conversation = self.db.scalar(
            select(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.organization_id == organization_id,
                Conversation.workspace_id == workspace_id,
            )
            .with_for_update()
        )

        if conversation is None:
            raise ValueError("Conversation not found")

        current_max = self.db.scalar(
            select(func.max(Message.sequence_number)).where(
                Message.conversation_id == conversation_id,
                Message.organization_id == organization_id,
                Message.workspace_id == workspace_id,
            )
        )

        return 0 if current_max is None else current_max + 1

    def create_message(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        role: str,
        content: str,
        sequence_number: int,
        message_metadata: dict | None = None,
    ) -> Message:
        """Persist a message without committing the transaction."""

        if role not in ("user", "assistant", "system"):
            raise ValueError("Invalid message role")

        if not content.strip():
            raise ValueError("Message content cannot be empty")

        if sequence_number < 0:
            raise ValueError("sequence_number cannot be negative")

        message = Message(
            id=uuid4(),
            organization_id=organization_id,
            workspace_id=workspace_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            sequence_number=sequence_number,
            message_metadata=message_metadata or {},
        )

        self.db.add(message)
        self.db.flush()
        self.db.refresh(message)

        return message

    def get_recent_messages(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int,
    ) -> list[Message]:
        """Retrieve the newest user/assistant messages chronologically."""

        if limit <= 0:
            raise ValueError("limit must be positive")

        statement = (
            select(Message)
            .join(
                Conversation,
                and_(
                    Message.conversation_id == Conversation.id,
                    Message.organization_id == Conversation.organization_id,
                    Message.workspace_id == Conversation.workspace_id,
                ),
            )
            .where(
                Message.conversation_id == conversation_id,
                Message.organization_id == organization_id,
                Message.workspace_id == workspace_id,
                Conversation.organization_id == organization_id,
                Conversation.workspace_id == workspace_id,
                Message.role.in_(("user", "assistant")),
            )
            .order_by(Message.sequence_number.desc())
            .limit(limit)
        )

        newest_first = list(self.db.scalars(statement).all())
        return list(reversed(newest_first))
