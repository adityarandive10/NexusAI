from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message
from app.modules.conversations.memory import ConversationMemoryService
from app.modules.conversations.repository import ConversationRepository
from app.modules.conversations.schemas import (
    CitationMetadataResponse,
    CitationSourceResponse,
    ConversationCreateRequest,
    ConversationListResponse,
    ConversationResponse,
    MessageListResponse,
    MessageResponse,
    SendMessageRequest,
    SendMessageResponse,
)
from app.modules.rag.orchestrator import RAGOrchestrator
from app.modules.rag.pipeline_schemas import RAGPipelineRequest


class ConversationServiceError(Exception):
    """Base exception for conversation service failures."""


class ConversationNotFoundError(ConversationServiceError):
    """The requested conversation does not exist in the tenant."""


class ConversationTurnInProgressError(ConversationServiceError):
    """Another message is currently being processed in this conversation."""


class ConversationGenerationError(ConversationServiceError):
    """The RAG pipeline failed while processing a user message."""


class ConversationPersistenceError(ConversationServiceError):
    """A conversation or message could not be persisted."""


class ConversationService:
    """Coordinate conversation persistence and RAG generation."""

    def __init__(
        self,
        *,
        db: Session,
        repository: ConversationRepository,
        memory_service: ConversationMemoryService,
        rag_orchestrator: RAGOrchestrator,
    ) -> None:
        self.db = db
        self.repository = repository
        self.memory_service = memory_service
        self.rag_orchestrator = rag_orchestrator

    def create_conversation(
        self,
        *,
        organization_id: UUID,
        workspace_id: UUID,
        user_id: UUID,
        request: ConversationCreateRequest,
    ) -> ConversationResponse:
        try:
            conversation = self.repository.create_conversation(
                organization_id=organization_id,
                workspace_id=workspace_id,
                created_by=user_id,
                title=request.title,
            )
            self.db.commit()
            self.db.refresh(conversation)
            return ConversationResponse.model_validate(conversation)
        except Exception as exc:
            self.db.rollback()
            raise ConversationPersistenceError(
                "Unable to create conversation."
            ) from exc

    def list_conversations(
        self,
        *,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> ConversationListResponse:
        try:
            conversations, total = self.repository.list_conversations(
                organization_id=organization_id,
                workspace_id=workspace_id,
                limit=limit,
                offset=offset,
            )
            return ConversationListResponse(
                items=[
                    ConversationResponse.model_validate(item) for item in conversations
                ],
                total=total,
            )
        except ValueError:
            raise
        except Exception as exc:
            raise ConversationPersistenceError("Unable to list conversations.") from exc

    def get_messages(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> MessageListResponse:
        self._require_conversation(
            conversation_id=conversation_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
        )

        try:
            messages, total = self.repository.get_messages(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
                limit=limit,
                offset=offset,
            )
            return MessageListResponse(
                items=[self._message_response(item) for item in messages],
                total=total,
            )
        except ValueError:
            raise
        except Exception as exc:
            raise ConversationPersistenceError(
                "Unable to retrieve conversation messages."
            ) from exc

    async def send_message(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
        request: SendMessageRequest,
    ) -> SendMessageResponse:
        self._require_conversation(
            conversation_id=conversation_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
        )

        # Load history BEFORE persisting the current question.
        try:
            history = self.memory_service.load_history(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
            )
        except Exception as exc:
            raise ConversationPersistenceError(
                "Unable to load previous conversation history."
            ) from exc

        # Reserve the user turn in a short transaction.
        try:
            sequence_number = self.repository.get_next_sequence_number(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
            )

            latest_message = self.db.scalar(
                select(Message)
                .where(
                    Message.conversation_id == conversation_id,
                    Message.organization_id == organization_id,
                    Message.workspace_id == workspace_id,
                )
                .order_by(Message.sequence_number.desc())
                .limit(1)
            )

            if (
                latest_message is not None
                and latest_message.role == "user"
                and latest_message.message_metadata.get("status") == "pending"
            ):
                self.db.rollback()
                raise ConversationTurnInProgressError(
                    "A message is already being processed for this conversation."
                )

            user_message = self.repository.create_message(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
                role="user",
                content=request.content,
                sequence_number=sequence_number,
                message_metadata={"status": "pending"},
            )
            self.db.commit()
            self.db.refresh(user_message)

        except ConversationTurnInProgressError:
            raise
        except Exception as exc:
            self.db.rollback()
            raise ConversationPersistenceError(
                "Unable to save the user message."
            ) from exc

        # The database lock has been released before calling the LLM.
        pipeline_request = RAGPipelineRequest(
            question=request.content,
            organization_id=organization_id,
            workspace_id=workspace_id,
            conversation_id=conversation_id,
            top_k=request.top_k,
            min_similarity=request.min_similarity,
        )

        try:
            result = await self.rag_orchestrator.run(
                pipeline_request,
                conversation_history=history,
                load_history=False,
            )
        except Exception as exc:
            self._mark_user_message_failed(user_message)
            raise ConversationGenerationError(
                "Unable to generate a response. Your question has been saved."
            ) from exc

        # Persist the assistant response and complete the user turn atomically.
        try:
            locked_conversation = self.db.scalar(
                select(Conversation)
                .where(
                    Conversation.id == conversation_id,
                    Conversation.organization_id == organization_id,
                    Conversation.workspace_id == workspace_id,
                )
                .with_for_update()
            )

            if locked_conversation is None:
                raise ConversationNotFoundError("Conversation not found.")

            latest_message = self.db.scalar(
                select(Message)
                .where(
                    Message.conversation_id == conversation_id,
                    Message.organization_id == organization_id,
                    Message.workspace_id == workspace_id,
                )
                .order_by(Message.sequence_number.desc())
                .limit(1)
            )

            if (
                latest_message is None
                or latest_message.id != user_message.id
                or latest_message.message_metadata.get("status") != "pending"
            ):
                raise ConversationTurnInProgressError(
                    "Conversation state changed while generating the response."
                )

            user_message.message_metadata = {"status": "completed"}

            assistant_sequence = self.repository.get_next_sequence_number(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
            )

            source_metadata: dict[str, Any] = {
                "citation_ids": list(result.citation_ids),
                "cited_sources": [
                    self._source_metadata(source) for source in result.cited_sources
                ],
                "invalid_citation_ids": list(result.invalid_citation_ids),
                "citations_valid": result.citations_valid,
                "has_citations": result.has_citations,
                "is_fully_cited": result.is_fully_cited,
                "retrieval_count": result.retrieval_count,
                "history_messages_used": result.history_messages_used,
            }

            assistant_message = self.repository.create_message(
                conversation_id=conversation_id,
                organization_id=organization_id,
                workspace_id=workspace_id,
                role="assistant",
                content=result.answer,
                sequence_number=assistant_sequence,
                message_metadata=source_metadata,
            )

            self.db.commit()
            self.db.refresh(user_message)
            self.db.refresh(assistant_message)

            return SendMessageResponse(
                user_message=self._message_response(user_message),
                assistant_message=self._message_response(assistant_message),
                citations=CitationMetadataResponse(
                    citation_ids=result.citation_ids,
                    cited_sources=[
                        CitationSourceResponse.model_validate(
                            self._source_metadata(source)
                        )
                        for source in result.cited_sources
                    ],
                    invalid_citation_ids=result.invalid_citation_ids,
                    citations_valid=result.citations_valid,
                    has_citations=result.has_citations,
                    is_fully_cited=result.is_fully_cited,
                ),
                retrieval_count=result.retrieval_count,
                history_messages_used=result.history_messages_used,
            )

        except Exception as exc:
            self.db.rollback()
            self._mark_user_message_failed(user_message)

            if isinstance(exc, ConversationServiceError):
                raise

            raise ConversationPersistenceError(
                "The response was generated but could not be saved."
            ) from exc

    def _require_conversation(
        self,
        *,
        conversation_id: UUID,
        organization_id: UUID,
        workspace_id: UUID,
    ) -> Conversation:
        conversation = self.repository.get_conversation(
            conversation_id=conversation_id,
            organization_id=organization_id,
            workspace_id=workspace_id,
        )
        if conversation is None:
            raise ConversationNotFoundError("Conversation not found.")
        return conversation

    def _mark_user_message_failed(self, user_message: Message) -> None:
        try:
            self.db.rollback()
            persisted_message = self.db.get(Message, user_message.id)
            if persisted_message is not None:
                persisted_message.message_metadata = {"status": "failed"}
                self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()

    @staticmethod
    def _source_metadata(source: Any) -> dict[str, Any]:
        return {
            "citation_id": source.citation_id,
            "chunk_id": str(source.chunk_id),
            "document_id": str(source.document_id),
            "document_name": source.document_name,
            "chunk_index": source.chunk_index,
            "similarity_score": source.similarity_score,
        }

    @staticmethod
    def _message_response(message: Message) -> MessageResponse:
        return MessageResponse.model_validate(message)
