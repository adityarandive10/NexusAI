from uuid import UUID


def build_document_storage_key(
    organization_id: UUID,
    document_id: UUID,
    file_extension: str,
) -> str:
    """Build a unique storage key for an organization document."""

    extension = file_extension.lower().lstrip(".")

    if not extension:
        raise ValueError("File extension cannot be empty")

    return f"organizations/{organization_id}/documents/{document_id}.{extension}"
