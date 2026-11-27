import logging
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.modules.documents.validation.validators import validate_upload
from app.storage.factory import get_storage_provider
from app.storage.keys import build_document_storage_key

logger = logging.getLogger("nexusai.documents")

CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
    ".txt": "text/plain",
}


def upload_document(
    db: Session,
    *,
    organization_id: UUID,
    workspace_id: UUID,
    uploaded_by: UUID,
    filename: str,
    file_content: bytes,
) -> Document:
    extension = validate_upload(filename, file_content)

    document_id = uuid4()

    storage_key = build_document_storage_key(
        organization_id=organization_id,
        document_id=document_id,
        file_extension=extension,
    )

    document = Document(
        id=document_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        uploaded_by=uploaded_by,
        original_filename=filename,
        file_extension=extension,
        content_type=CONTENT_TYPES[extension],
        size_bytes=len(file_content),
        storage_key=storage_key,
        status="uploaded",
    )

    storage = get_storage_provider()

    # Store the actual file first.
    storage.upload(
        file_content=file_content,
        storage_key=storage_key,
        content_type=CONTENT_TYPES[extension],
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)

    except Exception:
        db.rollback()

        try:
            storage.delete(storage_key)

        except Exception:
            logger.exception(
                "Failed to clean up uploaded file after database failure",
                extra={
                    "storage_key": storage_key,
                    "document_id": str(document_id),
                },
            )

        raise

    return document


def get_document(
    db: Session,
    *,
    organization_id: UUID,
    workspace_id: UUID,
    document_id: UUID,
) -> Document | None:
    return db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
            Document.workspace_id == workspace_id,
        )
    )


def list_documents(
    db: Session,
    *,
    organization_id: UUID,
    workspace_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Document], int]:
    filters = (
        Document.organization_id == organization_id,
        Document.workspace_id == workspace_id,
    )

    total = db.scalar(select(func.count(Document.id)).where(*filters)) or 0

    documents = db.scalars(
        select(Document)
        .where(*filters)
        .order_by(Document.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return list(documents), total


def delete_document(
    db: Session,
    *,
    organization_id: UUID,
    workspace_id: UUID,
    document_id: UUID,
) -> bool:
    document = get_document(
        db,
        organization_id=organization_id,
        workspace_id=workspace_id,
        document_id=document_id,
    )

    if document is None:
        return False

    storage = get_storage_provider()

    # Delete file first. If file deletion fails, retain metadata.
    storage.delete(document.storage_key)

    try:
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return True


def count_document_chunks(
    db: Session,
    *,
    document_id: UUID,
) -> int:
    return (
        db.scalar(
            select(func.count(DocumentChunk.id)).where(
                DocumentChunk.document_id == document_id
            )
        )
        or 0
    )


def list_document_chunks(
    db: Session,
    *,
    document_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[DocumentChunk], int]:
    filters = (DocumentChunk.document_id == document_id,)
    total = db.scalar(select(func.count(DocumentChunk.id)).where(*filters)) or 0
    chunks = db.scalars(
        select(DocumentChunk)
        .where(*filters)
        .order_by(DocumentChunk.chunk_index.asc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(chunks), total
