import re
from dataclasses import dataclass

from app.modules.rag.context import AssembledContext, ContextSource

_CITATION_PATTERN = re.compile(r"(?<![A-Za-z0-9_])\[(S\d+)\](?![A-Za-z0-9_])")


@dataclass(frozen=True, slots=True)
class CitationValidationResult:
    """Validated source references extracted from a generated answer."""

    extracted_citation_ids: tuple[str, ...]
    cited_sources: tuple[ContextSource, ...]
    invalid_citation_ids: tuple[str, ...]

    @property
    def is_valid(self) -> bool:
        """Whether every extracted citation refers to a known source."""
        return not self.invalid_citation_ids

    @property
    def has_citations(self) -> bool:
        """Whether the answer contains at least one recognized citation."""
        return bool(self.extracted_citation_ids)

    @property
    def is_fully_cited(self) -> bool:
        """Whether the answer contains citations and all IDs are valid."""
        return self.has_citations and self.is_valid


class CitationValidator:
    """Extract and validate source citations against assembled RAG context."""

    @staticmethod
    def extract_citation_ids(answer: str) -> tuple[str, ...]:
        """Extract unique citation IDs in the order they first appear."""

        if not isinstance(answer, str):
            raise TypeError("answer must be a string")

        return tuple(dict.fromkeys(_CITATION_PATTERN.findall(answer)))

    @staticmethod
    def validate(
        *,
        answer: str,
        context: AssembledContext,
    ) -> CitationValidationResult:
        """Validate answer citations and map valid IDs to context sources."""

        citation_ids = CitationValidator.extract_citation_ids(answer)

        source_map: dict[str, ContextSource] = {}

        for source in context.sources:
            if source.citation_id in source_map:
                raise ValueError("Assembled context contains duplicate citation IDs.")

            source_map[source.citation_id] = source

        cited_sources = tuple(
            source_map[citation_id]
            for citation_id in citation_ids
            if citation_id in source_map
        )

        invalid_citation_ids = tuple(
            citation_id for citation_id in citation_ids if citation_id not in source_map
        )

        return CitationValidationResult(
            extracted_citation_ids=citation_ids,
            cited_sources=cited_sources,
            invalid_citation_ids=invalid_citation_ids,
        )
