def _find_boundary(text: str, start: int, target_end: int) -> int:
    """
    Find a natural boundary near the target end of a chunk.
    """

    search_start = start + int((target_end - start) * 0.75)

    separators = [
        "\n\n",  # Paragraph boundary
        "\n",  # Line boundary
        ". ",  # Sentence boundary
        "? ",  # Question boundary
        "! ",  # Exclamation boundary
        " ",  # Word boundary
    ]

    for separator in separators:
        position = text.rfind(separator, search_start, target_end)

        if position != -1:
            if separator in {". ", "? ", "! "}:
                return position + 1

            return position

    # No suitable natural boundary found.
    # Fall back to the maximum allowed chunk size.
    return target_end


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[str]:
    """
    Divide text into chunks with overlapping content.

    Args:
        text: The cleaned document text.
        chunk_size: Maximum target size of each chunk in characters.
        overlap: Number of characters shared between consecutive chunks.

    Returns:
        A list of text chunks.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    if not text or not text.strip():
        return []

    chunks = []
    start = 0

    while start < len(text):
        target_end = min(start + chunk_size, len(text))

        if target_end == len(text):
            end = target_end
        else:
            end = _find_boundary(text, start, target_end)

        # Guarantee that the loop always moves forward.
        if end <= start:
            end = target_end

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        # Move forward while preserving overlapping context.
        next_start = end - overlap

        # Guarantee forward progress even in edge cases.
        start = max(start + 1, next_start)

    return chunks
