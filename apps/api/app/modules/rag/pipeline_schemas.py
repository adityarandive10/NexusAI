from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.rag.context import ContextSource


class RAGPipelineRequest(BaseModel):
    """Validated input contract for the RAG orchestration pipeline."""

    model_config = ConfigDict(frozen=True)

    question: str = Field(min_length=1, max_length=8000)
    organization_id: UUID
    workspace_id: UUID
    conversation_id: UUID | None = None

    top_k: int = Field(default=5, strict=True, ge=1, le=50)
    min_similarity: float | None = Field(
        default=None,
        strict=True,
        ge=0,
        le=1,
    )

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Question must not be empty or whitespace-only")
        return normalized


class RAGPipelineResult(BaseModel):
    """Structured result returned by the RAG orchestration pipeline."""

    model_config = ConfigDict(frozen=True)

    answer: str
    sources: tuple[ContextSource, ...]

    citation_ids: tuple[str, ...]
    cited_sources: tuple[ContextSource, ...]
    invalid_citation_ids: tuple[str, ...]

    retrieval_count: int = Field(ge=0)
    history_messages_used: int = Field(ge=0)

    citations_valid: bool
    has_citations: bool
    is_fully_cited: bool
