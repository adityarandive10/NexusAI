def validate_filename(filename: str) -> None:
    if not filename:
        raise ValueError("Filename cannot be empty")

    if len(filename) > 255:
        raise ValueError("Filename is too long")

    if "/" in filename or "\\" in filename:
        raise ValueError("Filename must not contain path separators")

    if any(ord(character) < 32 for character in filename):
        raise ValueError("Filename must not contain control characters")
