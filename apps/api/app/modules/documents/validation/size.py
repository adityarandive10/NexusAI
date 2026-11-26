from app.modules.documents.validation.policy import MAX_UPLOAD_SIZE_BYTES


def validate_file_size(file_size_bytes: int) -> None:
    if file_size_bytes < 0:
        raise ValueError("File size cannot be negative")

    if file_size_bytes > MAX_UPLOAD_SIZE_BYTES:
        raise ValueError("File exceeds the maximum allowed upload size")
