from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=8000)
    top_k: int = Field(default=5, strict=True, ge=1, le=50)
    min_similarity: float | None = Field(
        default=None,
        strict=True,
        ge=0,
        le=1,
    )

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Query must not be empty or whitespace-only")
        return normalized


class SemanticSearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_id: UUID
    document_id: UUID
    document_name: str
    chunk_index: int
    content: str
    similarity_score: float
    cosine_distance: float
    created_at: datetime


class SemanticSearchResponse(BaseModel):
    query: str
    results: list[SemanticSearchResult]
