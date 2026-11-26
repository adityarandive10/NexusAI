from pathlib import Path

from app.modules.documents.validation.policy import ALLOWED_EXTENSIONS


def validate_file_extension(filename: str) -> str:
    extension = Path(filename).suffix.lower()

    if not extension:
        raise ValueError("File must have an extension")

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("File extension is not allowed")

    return extension
