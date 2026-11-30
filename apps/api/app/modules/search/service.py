import math
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.modules.embeddings.service import EmbeddingService
from app.modules.search.schemas import (
    SemanticSearchRequest,
    SemanticSearchResponse,
    SemanticSearchResult,
)


async def search_workspace(
    db: Session,
    *,
    organization_id: UUID,
    workspace_id: UUID,
    embedding_service: EmbeddingService,
    query: str,
    top_k: int = 5,
    min_similarity: float | None = None,
) -> SemanticSearchResponse:
    request = SemanticSearchRequest(
        query=query,
        top_k=top_k,
        min_similarity=min_similarity,
    )
    query_embedding = await embedding_service.embed_text(request.query)

    cosine_distance = DocumentChunk.embedding.cosine_distance(query_embedding).label(
        "cosine_distance"
    )
    statement = (
        select(
            DocumentChunk,
            Document.original_filename,
            cosine_distance,
        )
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            Document.organization_id == organization_id,
            Document.workspace_id == workspace_id,
            Document.status == "completed",
            DocumentChunk.embedding.is_not(None),
        )
        .order_by(cosine_distance.asc(), DocumentChunk.id.asc())
        .limit(request.top_k)
    )

    if request.min_similarity is not None:
        statement = statement.where(cosine_distance <= 1.0 - request.min_similarity)

    rows = db.execute(statement).all()
    results = [
        SemanticSearchResult(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            document_name=document_name,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            similarity_score=1.0 - float(distance),
            cosine_distance=float(distance),
            created_at=chunk.created_at,
        )
        for chunk, document_name, distance in rows
        if math.isfinite(float(distance))
    ]

    return SemanticSearchResponse(
        query=request.query,
        results=results,
    )
