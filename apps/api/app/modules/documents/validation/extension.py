from pathlib import Path

from app.modules.documents.validation.policy import ALLOWED_EXTENSIONS


class UnsupportedFileTypeError(ValueError):
    """Raised when an upload uses a file extension the service does not support."""


def validate_file_extension(filename: str) -> str:
    extension = Path(filename).suffix.lower()

    if not extension:
        raise ValueError("File must have an extension")

    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError("Only PDF, DOCX, and TXT files are supported")

    return extension
