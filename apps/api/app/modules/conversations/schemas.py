from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Conversation title must not be empty")
        return normalized


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    workspace_id: UUID
    created_by: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    items: list[ConversationResponse]
    total: int = Field(ge=0)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    workspace_id: UUID
    conversation_id: UUID
    role: str
    content: str
    sequence_number: int = Field(ge=0)
    metadata: dict[str, Any] = Field(validation_alias="message_metadata")
    created_at: datetime


class MessageListResponse(BaseModel):
    items: list[MessageResponse]
    total: int = Field(ge=0)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=8000)
    top_k: int = Field(default=5, strict=True, ge=1, le=50)
    min_similarity: float | None = Field(
        default=None,
        strict=True,
        ge=0,
        le=1,
    )

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Message content must not be empty or whitespace-only")
        return normalized


class CitationSourceResponse(BaseModel):
    citation_id: str
    chunk_id: UUID
    document_id: UUID
    document_name: str
    chunk_index: int = Field(ge=0)
    similarity_score: float


class CitationMetadataResponse(BaseModel):
    citation_ids: tuple[str, ...]
    cited_sources: tuple[CitationSourceResponse, ...]
    invalid_citation_ids: tuple[str, ...]
    citations_valid: bool
    has_citations: bool
    is_fully_cited: bool


class SendMessageResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse
    citations: CitationMetadataResponse
    retrieval_count: int = Field(ge=0)
    history_messages_used: int = Field(ge=0)
