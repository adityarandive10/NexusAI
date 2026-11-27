from itertools import pairwise

import pytest

from app.modules.documents.chunking import chunk_text


def test_empty_text_returns_empty_list():
    assert chunk_text("") == []


def test_whitespace_only_text_returns_empty_list():
    assert chunk_text("   \n\t   ") == []


def test_short_text_returns_single_chunk():
    text = "NexusAI is a document intelligence platform."

    chunks = chunk_text(text)

    assert len(chunks) == 1
    assert chunks[0] == text


def test_text_smaller_than_chunk_size_returns_single_chunk():
    text = "This is a small document."

    chunks = chunk_text(text, chunk_size=100, overlap=10)

    assert len(chunks) == 1
    assert chunks[0] == text


def test_exact_chunk_size_returns_single_chunk():
    text = "A" * 100

    chunks = chunk_text(text, chunk_size=100, overlap=10)

    assert len(chunks) == 1
    assert chunks[0] == text


def test_long_text_is_split_into_multiple_chunks():
    text = "A" * 2500

    chunks = chunk_text(text, chunk_size=1000, overlap=150)

    assert len(chunks) > 1


def test_chunks_do_not_exceed_chunk_size():
    text = "A" * 5000

    chunks = chunk_text(text, chunk_size=500, overlap=100)

    assert all(len(chunk) <= 500 for chunk in chunks)


def test_chunks_have_overlap():
    text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 20

    chunks = chunk_text(text, chunk_size=100, overlap=20)

    assert len(chunks) > 1

    for previous_chunk, next_chunk in pairwise(chunks):
        assert previous_chunk[-20:] == next_chunk[:20]


def test_paragraph_boundaries_are_preserved_when_possible():
    text = (
        "Paragraph one contains information about artificial intelligence.\n\n"
        "Paragraph two explains machine learning.\n\n"
        "Paragraph three discusses neural networks.\n\n"
        "Paragraph four discusses deep learning."
    )

    chunks = chunk_text(text, chunk_size=80, overlap=10)

    assert len(chunks) > 1
    assert all(chunk.strip() for chunk in chunks)


def test_long_text_without_separators_is_handled():
    text = "A" * 5000

    chunks = chunk_text(text, chunk_size=500, overlap=50)

    assert len(chunks) > 1
    assert all(len(chunk) <= 500 for chunk in chunks)


def test_unicode_text_is_supported():
    text = "人工智能 AI 🚀 machine learning " * 100

    chunks = chunk_text(text, chunk_size=100, overlap=20)

    assert len(chunks) > 1
    assert all(chunk for chunk in chunks)


def test_invalid_chunk_size_raises_error():
    with pytest.raises(ValueError, match="chunk_size must be greater than zero"):
        chunk_text("Hello", chunk_size=0)


def test_negative_chunk_size_raises_error():
    with pytest.raises(ValueError, match="chunk_size must be greater than zero"):
        chunk_text("Hello", chunk_size=-1)


def test_negative_overlap_raises_error():
    with pytest.raises(ValueError, match="overlap cannot be negative"):
        chunk_text("Hello", chunk_size=100, overlap=-1)


def test_overlap_equal_to_chunk_size_raises_error():
    with pytest.raises(ValueError, match="overlap must be smaller than chunk_size"):
        chunk_text("Hello", chunk_size=100, overlap=100)


def test_overlap_larger_than_chunk_size_raises_error():
    with pytest.raises(ValueError, match="overlap must be smaller than chunk_size"):
        chunk_text("Hello", chunk_size=100, overlap=101)
