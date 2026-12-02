from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message


class ConversationRepository:
    """Tenant-scoped access to conversation messages."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_recent_messages(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int,
    ) -> list[Message]:
        """Retrieve the newest user/assistant messages in chronological order."""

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
