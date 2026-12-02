from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.models.message import Message


DEFAULT_MAX_HISTORY_TOKENS = 4000
DEFAULT_MAX_HISTORY_MESSAGES = 30


@dataclass(frozen=True, slots=True)
class ConversationHistoryMessage:
    """A safe, normalized message included in the LLM conversation history."""

    role: str
    content: str


@dataclass(frozen=True, slots=True)
class ConversationHistory:
    """Bounded chronological conversation history."""

    messages: tuple[ConversationHistoryMessage, ...]
    estimated_tokens: int

    @property
    def is_empty(self) -> bool:
        return not self.messages


class ConversationRepositoryProtocol(Protocol):
    """Repository interface used by the memory service."""

    def get_recent_messages(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int,
    ) -> list[Message]: ...


class ConversationMemoryService:
    """Load and bound conversation history for downstream AI services."""

    def __init__(
        self,
        repository: ConversationRepositoryProtocol,
        *,
        max_history_tokens: int = DEFAULT_MAX_HISTORY_TOKENS,
        max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES,
    ) -> None:
        if max_history_tokens <= 0:
            raise ValueError("max_history_tokens must be positive")

        if max_history_messages <= 0:
            raise ValueError("max_history_messages must be positive")

        self.repository = repository
        self.max_history_tokens = max_history_tokens
        self.max_history_messages = max_history_messages

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Estimate tokens using a simple four-characters-per-token heuristic."""

        if not text:
            return 0

        return (len(text) + 3) // 4

    def load_history(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
    ) -> ConversationHistory:
        """Load recent tenant-scoped history within the configured budget."""

        records = self.repository.get_recent_messages(
            conversation_id=conversation_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
            limit=self.max_history_messages,
        )

        selected: list[ConversationHistoryMessage] = []
        used_tokens = 0

        # Records are chronological. Walk backward to prioritize recent messages.
        for record in reversed(records):
            if record.role not in ("user", "assistant"):
                continue

            content = record.content.strip()
            if not content:
                continue

            message_tokens = self.estimate_tokens(content)

            # Do not split messages or skip newer messages to include older ones.
            if used_tokens + message_tokens > self.max_history_tokens:
                break

            selected.append(
                ConversationHistoryMessage(
                    role=record.role,
                    content=content,
                )
            )
            used_tokens += message_tokens

        selected.reverse()

        return ConversationHistory(
            messages=tuple(selected),
            estimated_tokens=used_tokens,
        )
