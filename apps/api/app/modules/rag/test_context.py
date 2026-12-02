from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.rag.context import ContextAssembler
from app.modules.search.schemas import SemanticSearchResult


def make_result(
    *,
    content: str,
    document_name: str = "handbook.pdf",
    similarity_score: float = 0.9,
    chunk_index: int = 0,
) -> SemanticSearchResult:
    return SemanticSearchResult(
        chunk_id=uuid4(),
        document_id=uuid4(),
        document_name=document_name,
        chunk_index=chunk_index,
        content=content,
        similarity_score=similarity_score,
        cosine_distance=1.0 - similarity_score,
        created_at=datetime.now(UTC),
    )


def test_assemble_empty_results() -> None:
    assembler = ContextAssembler()

    result = assembler.assemble([])

    assert result.context_text == ""
    assert result.sources == ()
    assert result.total_chunks == 0
    assert result.estimated_tokens == 0


def test_assemble_formats_sources_and_citations() -> None:
    assembler = ContextAssembler()

    results = [
        make_result(
            content="Employees receive 20 annual leave days.",
            document_name="Employee Handbook.pdf",
            chunk_index=0,
        ),
        make_result(
            content="Leave requests require manager approval.",
            document_name="Employee Handbook.pdf",
            chunk_index=1,
        ),
    ]

    assembled = assembler.assemble(results)

    assert assembled.total_chunks == 2
    assert len(assembled.sources) == 2

    assert assembled.sources[0].citation_id == "S1"
    assert assembled.sources[1].citation_id == "S2"

    assert "[S1]" in assembled.context_text
    assert "[S2]" in assembled.context_text
    assert "Employee Handbook.pdf" in assembled.context_text
    assert "Employees receive 20 annual leave days." in assembled.context_text
    assert "Leave requests require manager approval." in assembled.context_text


def test_assemble_removes_duplicate_content() -> None:
    assembler = ContextAssembler()

    results = [
        make_result(content="Employees receive 20 annual leave days."),
        make_result(content="  EMPLOYEES receive 20 annual leave days.  "),
    ]

    assembled = assembler.assemble(results)

    assert assembled.total_chunks == 1
    assert len(assembled.sources) == 1


def test_assemble_skips_empty_content() -> None:
    assembler = ContextAssembler()

    results = [
        make_result(content="   "),
        make_result(content="Valid document content."),
    ]

    assembled = assembler.assemble(results)

    assert assembled.total_chunks == 1
    assert "Valid document content." in assembled.context_text


def test_assemble_respects_max_sources() -> None:
    assembler = ContextAssembler(max_sources=2)

    results = [
        make_result(content="First source."),
        make_result(content="Second source."),
        make_result(content="Third source."),
    ]

    assembled = assembler.assemble(results)

    assert assembled.total_chunks == 2
    assert [source.citation_id for source in assembled.sources] == [
        "S1",
        "S2",
    ]


def test_assemble_respects_context_character_budget() -> None:
    assembler = ContextAssembler(max_context_chars=100)

    results = [
        make_result(content="A" * 30),
        make_result(content="B" * 30),
        make_result(content="C" * 30),
    ]

    assembled = assembler.assemble(results)

    assert len(assembled.context_text) <= 100
    assert assembled.total_chunks < 3


def test_assemble_skips_chunk_that_does_not_fit() -> None:
    assembler = ContextAssembler(max_context_chars=100)

    results = [
        make_result(content="A" * 200),
        make_result(content="Short content that should fit."),
    ]

    assembled = assembler.assemble(results)

    assert assembled.total_chunks == 1
    assert "Short content that should fit." in assembled.context_text
    assert "A" * 200 not in assembled.context_text


def test_estimated_tokens_are_approximately_four_chars_per_token() -> None:
    assembler = ContextAssembler()

    results = [
        make_result(content="12345678"),
    ]

    assembled = assembler.assemble(results)

    assert assembled.estimated_tokens == (len(assembled.context_text) + 3) // 4


def test_invalid_context_limits_are_rejected() -> None:
    with pytest.raises(ValueError):
        ContextAssembler(max_context_chars=0)

    with pytest.raises(ValueError):
        ContextAssembler(max_sources=0)
