import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.workspace_membership import WorkspaceMembership
from app.modules.auth.authorization import require_workspace_roles
from app.modules.embeddings import create_embedding_service
from app.modules.search.schemas import (
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from app.modules.search.service import search_workspace
from app.providers.embeddings.base import EmbeddingError

logger = logging.getLogger("nexusai.search")

router = APIRouter(
    prefix="/workspaces/{workspace_id}/search",
    tags=["Search"],
)

WorkspaceViewer = Annotated[
    WorkspaceMembership,
    Depends(require_workspace_roles("admin", "editor", "viewer")),
]
DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


@router.post(
    "",
    response_model=SemanticSearchResponse,
)
async def semantic_search_endpoint(
    workspace_id: UUID,
    request: SemanticSearchRequest,
    workspace_membership: WorkspaceViewer,
    db: DatabaseSession,
) -> SemanticSearchResponse:
    try:
        embedding_service = create_embedding_service()
        return await search_workspace(
            db,
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            embedding_service=embedding_service,
            query=request.query,
            top_k=request.top_k,
            min_similarity=request.min_similarity,
        )
    except EmbeddingError as exc:
        logger.warning(
            "Semantic search embedding failed",
            extra={
                "workspace_id": str(workspace_id),
                "error_type": type(exc).__name__,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Semantic search is temporarily unavailable.",
        ) from None
