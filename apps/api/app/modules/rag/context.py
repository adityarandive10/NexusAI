from dataclasses import dataclass
from uuid import UUID

from app.modules.search.schemas import SemanticSearchResult


@dataclass(frozen=True, slots=True)
class ContextSource:
    """A retrieved source selected for the LLM context."""

    citation_id: str
    chunk_id: UUID
    document_id: UUID
    document_name: str
    chunk_index: int
    content: str
    similarity_score: float


@dataclass(frozen=True, slots=True)
class AssembledContext:
    """The formatted context and its source metadata."""

    context_text: str
    sources: tuple[ContextSource, ...]
    total_chunks: int
    estimated_tokens: int


class ContextAssembler:
    """Builds bounded, deduplicated context from semantic search results."""

    def __init__(
        self,
        *,
        max_context_chars: int = 12_000,
        max_sources: int = 8,
    ) -> None:
        if max_context_chars <= 0:
            raise ValueError("max_context_chars must be positive")

        if max_sources <= 0:
            raise ValueError("max_sources must be positive")

        self.max_context_chars = max_context_chars
        self.max_sources = max_sources

    @staticmethod
    def _normalize_for_deduplication(content: str) -> str:
        """Normalize whitespace and case for duplicate detection."""

        return " ".join(content.split()).casefold()

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Estimate token count using a conservative character heuristic."""

        if not text:
            return 0

        return (len(text) + 3) // 4

    def assemble(
        self,
        results: list[SemanticSearchResult],
    ) -> AssembledContext:
        """Select and format relevant results into bounded LLM context."""

        sources: list[ContextSource] = []
        seen_content: set[str] = set()
        formatted_sections: list[str] = []

        used_chars = 0

        for result in results:
            if len(sources) >= self.max_sources:
                break

            content = result.content.strip()

            if not content:
                continue

            normalized_content = self._normalize_for_deduplication(content)

            if not normalized_content:
                continue

            if normalized_content in seen_content:
                continue

            citation_id = f"S{len(sources) + 1}"

            section = (
                f"[{citation_id}]\n"
                f"Document: {result.document_name}\n"
                f"Content:\n{content}"
            )

            section_length = len(section)

            # Include the separator between context sections in the budget.
            separator_length = 2 if formatted_sections else 0
            required_chars = section_length + separator_length

            if used_chars + required_chars > self.max_context_chars:
                # Do not partially truncate a source.
                continue

            source = ContextSource(
                citation_id=citation_id,
                chunk_id=result.chunk_id,
                document_id=result.document_id,
                document_name=result.document_name,
                chunk_index=result.chunk_index,
                content=content,
                similarity_score=result.similarity_score,
            )

            sources.append(source)
            formatted_sections.append(section)
            seen_content.add(normalized_content)
            used_chars += required_chars

        context_text = "\n\n".join(formatted_sections)

        return AssembledContext(
            context_text=context_text,
            sources=tuple(sources),
            total_chunks=len(sources),
            estimated_tokens=self._estimate_tokens(context_text),
        )
