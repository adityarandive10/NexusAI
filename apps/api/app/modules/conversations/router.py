import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.workspace_membership import WorkspaceMembership
from app.modules.auth.authorization import require_workspace_roles
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.conversations.memory import ConversationMemoryService
from app.modules.conversations.repository import ConversationRepository
from app.modules.conversations.schemas import (
    ConversationCreateRequest,
    ConversationListResponse,
    ConversationResponse,
    MessageListResponse,
    SendMessageRequest,
    SendMessageResponse,
)
from app.modules.conversations.service import (
    ConversationGenerationError,
    ConversationNotFoundError,
    ConversationPersistenceError,
    ConversationService,
    ConversationTurnInProgressError,
)
from app.modules.embeddings import create_embedding_service
from app.modules.rag.citations import CitationValidator
from app.modules.rag.context import ContextAssembler
from app.modules.rag.generation import RAGGenerationService
from app.modules.rag.orchestrator import RAGOrchestrator
from app.providers.embeddings.base import EmbeddingError
from app.providers.llm.openai import OpenAILLMProvider

logger = logging.getLogger("nexusai.conversations")

router = APIRouter(
    prefix="/workspaces/{workspace_id}/conversations",
    tags=["Conversations"],
)

workspace_viewer_dependency = require_workspace_roles(
    "admin",
    "editor",
    "viewer",
)


def get_conversation_service(
    db: Session = Depends(get_db),
) -> ConversationService:
    """Construct the conversation service using configured providers."""

    settings = get_settings()

    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is not configured.",
        )

    try:
        repository = ConversationRepository(db)
        memory_service = ConversationMemoryService(repository)
        embedding_service = create_embedding_service()

        llm_provider = OpenAILLMProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )

        generation_service = RAGGenerationService(
            provider=llm_provider,
        )

        rag_orchestrator = RAGOrchestrator(
            db=db,
            embedding_service=embedding_service,
            memory_service=memory_service,
            context_assembler=ContextAssembler(),
            generation_service=generation_service,
            citation_validator=CitationValidator(),
        )

        return ConversationService(
            db=db,
            repository=repository,
            memory_service=memory_service,
            rag_orchestrator=rag_orchestrator,
        )

    except (EmbeddingError, ValueError) as exc:
        logger.exception(
            "Conversation service configuration failed",
            extra={"error_type": type(exc).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is temporarily unavailable.",
        ) from None


def _raise_service_http_error(exc: Exception) -> None:
    """Translate known service exceptions into safe HTTP responses."""

    if isinstance(exc, ConversationNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        ) from exc

    if isinstance(exc, ConversationTurnInProgressError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if isinstance(exc, ConversationGenerationError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    if isinstance(exc, ConversationPersistenceError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Conversation operation failed.",
        ) from exc

    raise exc


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation_endpoint(
    workspace_id: UUID,
    request: ConversationCreateRequest,
    workspace_membership: WorkspaceMembership = Depends(workspace_viewer_dependency),
    current_user: AuthenticatedUser = Depends(get_current_user),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> ConversationResponse:
    try:
        return conversation_service.create_conversation(
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            user_id=current_user.id,
            request=request,
        )
    except (
        ConversationNotFoundError,
        ConversationTurnInProgressError,
        ConversationGenerationError,
        ConversationPersistenceError,
    ) as exc:
        _raise_service_http_error(exc)


@router.get(
    "",
    response_model=ConversationListResponse,
)
def list_conversations_endpoint(
    workspace_id: UUID,
    workspace_membership: WorkspaceMembership = Depends(workspace_viewer_dependency),
    conversation_service: ConversationService = Depends(get_conversation_service),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ConversationListResponse:
    try:
        return conversation_service.list_conversations(
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except (
        ConversationNotFoundError,
        ConversationTurnInProgressError,
        ConversationGenerationError,
        ConversationPersistenceError,
    ) as exc:
        _raise_service_http_error(exc)


@router.get(
    "/{conversation_id}/messages",
    response_model=MessageListResponse,
)
def get_conversation_messages_endpoint(
    workspace_id: UUID,
    conversation_id: UUID,
    workspace_membership: WorkspaceMembership = Depends(workspace_viewer_dependency),
    conversation_service: ConversationService = Depends(get_conversation_service),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> MessageListResponse:
    try:
        return conversation_service.get_messages(
            conversation_id=conversation_id,
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except (
        ConversationNotFoundError,
        ConversationTurnInProgressError,
        ConversationGenerationError,
        ConversationPersistenceError,
    ) as exc:
        _raise_service_http_error(exc)


@router.post(
    "/{conversation_id}/messages",
    response_model=SendMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_conversation_message_endpoint(
    workspace_id: UUID,
    conversation_id: UUID,
    request: SendMessageRequest,
    workspace_membership: WorkspaceMembership = Depends(workspace_viewer_dependency),
    conversation_service: ConversationService = Depends(get_conversation_service),
) -> SendMessageResponse:
    try:
        return await conversation_service.send_message(
            conversation_id=conversation_id,
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            request=request,
        )
    except (
        ConversationNotFoundError,
        ConversationTurnInProgressError,
        ConversationGenerationError,
        ConversationPersistenceError,
    ) as exc:
        _raise_service_http_error(exc)


# ruff: noqa: B008
