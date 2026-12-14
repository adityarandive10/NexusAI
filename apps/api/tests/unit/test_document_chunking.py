from itertools import pairwise

import pytest

from app.modules.documents.chunking import chunk_text


def test_chunk_text_returns_empty_for_empty_input():
    assert chunk_text("") == []
    assert chunk_text("   \n\t") == []


def test_chunk_text_returns_single_chunk_for_short_text():
    text = "This is a short document."

    assert chunk_text(text) == [text]


def test_chunk_text_rejects_invalid_chunk_size():
    with pytest.raises(ValueError, match="chunk_size"):
        chunk_text("some text", chunk_size=0)


def test_chunk_text_rejects_negative_overlap():
    with pytest.raises(ValueError, match="overlap"):
        chunk_text("some text", overlap=-1)


def test_chunk_text_rejects_overlap_equal_to_chunk_size():
    with pytest.raises(ValueError, match="smaller"):
        chunk_text("some text", chunk_size=100, overlap=100)


def test_chunk_text_rejects_overlap_greater_than_chunk_size():
    with pytest.raises(ValueError, match="smaller"):
        chunk_text("some text", chunk_size=100, overlap=150)


def test_chunk_text_respects_maximum_chunk_size_for_unbroken_text():
    text = "A" * 500

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert all(chunk for chunk in chunks)


def test_chunk_text_preserves_content_for_unbroken_text():
    text = "A" * 500

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    # Every original character must appear in the resulting chunk sequence.
    combined = "".join(chunks)

    assert len(combined) >= len(text)


def test_chunk_text_uses_paragraph_boundaries():
    text = (
        "Paragraph one contains important information. " * 10
        + "\n\n"
        + "Paragraph two contains different information. " * 10
    )

    chunks = chunk_text(
        text,
        chunk_size=300,
        overlap=50,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 300 for chunk in chunks)


def test_chunk_text_uses_sentence_boundaries():
    text = (
        "This is sentence one. "
        "This is sentence two. "
        "This is sentence three. "
        "This is sentence four. "
        "This is sentence five. "
    ) * 10

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_chunk_text_preserves_overlap_between_chunks():
    text = "A" * 500

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    for previous, current in pairwise(chunks):
        assert previous[-20:] == current[:20]


def test_chunk_text_handles_large_overlap_safely():
    text = "A" * 1000

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=90,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert all(chunk for chunk in chunks)


def test_chunk_text_handles_single_character_and_unicode_input():
    assert chunk_text("x") == ["x"]

    text = "你好世界🙂 café Ελληνικά 日本語"
    chunks = chunk_text(text, chunk_size=8, overlap=2)

    assert all(chunk for chunk in chunks)
    assert all(len(chunk) <= 8 for chunk in chunks)
    reconstructed = chunks[0] + "".join(chunk[2:] for chunk in chunks[1:])
    assert reconstructed == text


def test_chunk_text_preserves_unbroken_source_and_makes_forward_progress():
    text = "é🙂" * 150
    overlap = 4
    chunks = chunk_text(text, chunk_size=20, overlap=overlap)

    reconstructed = chunks[0] + "".join(chunk[overlap:] for chunk in chunks[1:])

    assert reconstructed == text
    assert len(chunks) == 19
    assert all(len(chunk) <= 20 for chunk in chunks)


def test_chunk_text_handles_a_very_long_paragraph():
    text = "word " * 1200
    chunks = chunk_text(text, chunk_size=120, overlap=20)

    assert len(chunks) > 10
    assert all(len(chunk) <= 120 for chunk in chunks)
    assert all("word" in chunk for chunk in chunks)


def test_chunk_text_handles_multiple_blank_lines_without_losing_words():
    text = "first section\n\n\n\nsecond section\n\n\nthird section"
    chunks = chunk_text(text, chunk_size=20, overlap=4)

    chunk_text_combined = " ".join(chunks)
    assert "first" in chunk_text_combined
    assert "second" in chunk_text_combined
    assert "third" in chunk_text_combined
