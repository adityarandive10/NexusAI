from uuid import uuid4

import pytest

from app.modules.rag.citations import CitationValidator
from app.modules.rag.context import AssembledContext, ContextSource


def make_source(citation_id: str, document_name: str) -> ContextSource:
    return ContextSource(
        citation_id=citation_id,
        chunk_id=uuid4(),
        document_id=uuid4(),
        document_name=document_name,
        chunk_index=0,
        content=f"Content from {document_name}.",
        similarity_score=0.95,
    )


def make_context() -> AssembledContext:
    sources = (
        make_source("S1", "Employee Handbook"),
        make_source("S2", "Leave Policy"),
    )

    return AssembledContext(
        context_text=(
            "[S1] Employees receive 20 days of annual leave.\n"
            "[S2] Unused leave may be carried forward."
        ),
        sources=sources,
        total_chunks=2,
        estimated_tokens=30,
    )


def test_extracts_single_citation():
    result = CitationValidator.extract_citation_ids(
        "Employees receive 20 days of leave [S1]."
    )

    assert result == ("S1",)


def test_extracts_multiple_citations_in_order():
    result = CitationValidator.extract_citation_ids(
        "Leave is available [S1]. Carry-forward is explained in [S2]."
    )

    assert result == ("S1", "S2")


def test_removes_duplicate_citations_while_preserving_order():
    result = CitationValidator.extract_citation_ids(
        "First [S1], then [S2], and again [S1]."
    )

    assert result == ("S1", "S2")


def test_does_not_extract_invalid_citation_formats():
    result = CitationValidator.extract_citation_ids(
        "Examples: [X1], [S], [S-1], and [S1extra]."
    )

    assert result == ()


def test_validates_citations_and_maps_sources():
    context = make_context()

    result = CitationValidator.validate(
        answer="Employees receive 20 days [S1].",
        context=context,
    )

    assert result.is_valid
    assert result.has_citations
    assert result.extracted_citation_ids == ("S1",)
    assert len(result.cited_sources) == 1
    assert result.cited_sources[0].document_name == "Employee Handbook"
    assert result.invalid_citation_ids == ()


def test_validates_multiple_sources():
    context = make_context()

    result = CitationValidator.validate(
        answer="Annual leave is available [S1]. Carry-forward is covered [S2].",
        context=context,
    )

    assert result.is_valid
    assert len(result.cited_sources) == 2
    assert result.cited_sources[0].document_name == "Employee Handbook"
    assert result.cited_sources[1].document_name == "Leave Policy"


def test_detects_fabricated_citation():
    context = make_context()

    result = CitationValidator.validate(
        answer="The policy provides 30 days [S99].",
        context=context,
    )

    assert not result.is_valid
    assert result.invalid_citation_ids == ("S99",)
    assert result.cited_sources == ()


def test_reports_valid_and_invalid_citations_together():
    context = make_context()

    result = CitationValidator.validate(
        answer="The policy provides 20 days [S1] and 30 days [S99].",
        context=context,
    )

    assert not result.is_valid
    assert result.extracted_citation_ids == ("S1", "S99")
    assert len(result.cited_sources) == 1
    assert result.cited_sources[0].document_name == "Employee Handbook"
    assert result.invalid_citation_ids == ("S99",)


def test_answer_without_citations_is_valid_but_has_no_citations():
    context = make_context()

    result = CitationValidator.validate(
        answer="I could not find enough information.",
        context=context,
    )

    assert result.is_valid
    assert not result.has_citations
    assert result.cited_sources == ()
    assert result.invalid_citation_ids == ()


def test_rejects_non_string_answer():
    with pytest.raises(TypeError, match="answer must be a string"):
        CitationValidator.extract_citation_ids(None)


def test_rejects_duplicate_source_identifiers():
    duplicate_source = make_source("S1", "Another Document")

    context = AssembledContext(
        context_text="[S1] Example content.",
        sources=(
            make_source("S1", "Employee Handbook"),
            duplicate_source,
        ),
        total_chunks=2,
        estimated_tokens=10,
    )

    with pytest.raises(ValueError, match="duplicate citation IDs"):
        CitationValidator.validate(
            answer="Example [S1].",
            context=context,
        )


def test_is_fully_cited_when_all_citations_are_valid():
    context = make_context()

    result = CitationValidator.validate(
        answer="Annual leave is available [S1].",
        context=context,
    )

    assert result.is_valid is True
    assert result.has_citations is True
    assert result.is_fully_cited is True


def test_is_not_fully_cited_when_answer_has_no_citations():
    context = make_context()

    result = CitationValidator.validate(
        answer="I could not find enough information.",
        context=context,
    )

    assert result.is_valid is True
    assert result.has_citations is False
    assert result.is_fully_cited is False


def test_is_not_fully_cited_when_answer_has_invalid_citations():
    context = make_context()

    result = CitationValidator.validate(
        answer="The policy provides 30 days [S99].",
        context=context,
    )

    assert result.is_valid is False
    assert result.has_citations is True
    assert result.is_fully_cited is False


def test_is_not_fully_cited_when_valid_and_invalid_citations_are_mixed():
    context = make_context()

    result = CitationValidator.validate(
        answer="The policy provides 20 days [S1] and 30 days [S99].",
        context=context,
    )

    assert result.is_valid is False
    assert result.has_citations is True
    assert result.is_fully_cited is False
