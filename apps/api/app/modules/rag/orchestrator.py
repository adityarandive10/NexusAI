from sqlalchemy.orm import Session

from app.modules.conversations.memory import (
    ConversationHistory,
    ConversationMemoryService,
)
from app.modules.embeddings.service import EmbeddingService
from app.modules.rag.citations import CitationValidator
from app.modules.rag.context import ContextAssembler
from app.modules.rag.generation import RAGGenerationService
from app.modules.rag.pipeline_errors import (
    RAGMemoryError,
    RAGPipelineCitationError,
    RAGPipelineGenerationError,
    RAGRetrievalError,
)
from app.modules.rag.pipeline_schemas import (
    RAGPipelineRequest,
    RAGPipelineResult,
)
from app.modules.search.service import search_workspace


class RAGOrchestrator:
    """Coordinate the end-to-end retrieval-augmented generation pipeline."""

    def __init__(
        self,
        *,
        db: Session,
        embedding_service: EmbeddingService,
        memory_service: ConversationMemoryService,
        context_assembler: ContextAssembler,
        generation_service: RAGGenerationService,
        citation_validator: CitationValidator,
    ) -> None:
        self.db = db
        self.embedding_service = embedding_service
        self.memory_service = memory_service
        self.context_assembler = context_assembler
        self.generation_service = generation_service
        self.citation_validator = citation_validator

    async def run(
        self,
        request: RAGPipelineRequest,
        *,
        conversation_history: ConversationHistory | None = None,
        load_history: bool = True,
    ) -> RAGPipelineResult:
        """Execute retrieval, context assembly, generation, and validation."""

        if request.conversation_id is not None and load_history:
            try:
                conversation_history = self.memory_service.load_history(
                    conversation_id=request.conversation_id,
                    organization_id=request.organization_id,
                    workspace_id=request.workspace_id,
                )
            except Exception as exc:
                raise RAGMemoryError("Unable to load conversation history.") from exc

        try:
            search_response = await search_workspace(
                self.db,
                organization_id=request.organization_id,
                workspace_id=request.workspace_id,
                embedding_service=self.embedding_service,
                query=request.question,
                top_k=request.top_k,
                min_similarity=request.min_similarity,
            )
        except Exception as exc:
            raise RAGRetrievalError("Workspace document retrieval failed.") from exc

        try:
            assembled_context = self.context_assembler.assemble(search_response.results)
        except Exception as exc:
            raise RAGRetrievalError(
                "Unable to assemble retrieved document context."
            ) from exc

        try:
            generation_result = await self.generation_service.generate(
                question=request.question,
                context=assembled_context,
                conversation_history=conversation_history,
            )
        except Exception as exc:
            raise RAGPipelineGenerationError(
                "Unable to generate a RAG response."
            ) from exc

        try:
            citation_result = self.citation_validator.validate(
                answer=generation_result.answer,
                context=assembled_context,
            )
        except Exception as exc:
            raise RAGPipelineCitationError(
                "Unable to validate answer citations."
            ) from exc

        history_messages_used = (
            len(conversation_history.messages)
            if conversation_history is not None
            else 0
        )

        return RAGPipelineResult(
            answer=generation_result.answer,
            sources=generation_result.sources,
            citation_ids=citation_result.extracted_citation_ids,
            cited_sources=citation_result.cited_sources,
            invalid_citation_ids=citation_result.invalid_citation_ids,
            retrieval_count=len(search_response.results),
            history_messages_used=history_messages_used,
            citations_valid=citation_result.is_valid,
            has_citations=citation_result.has_citations,
            is_fully_cited=citation_result.is_fully_cited,
        )
