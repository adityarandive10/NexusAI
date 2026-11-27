import logging
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.jobs.enqueue import enqueue_document_processing
from app.models.workspace_membership import WorkspaceMembership
from app.modules.auth.authorization import require_workspace_roles
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.documents.schemas import (
    DocumentChunkListResponse,
    DocumentListResponse,
    DocumentResponse,
)
from app.modules.documents.service import (
    count_document_chunks,
    delete_document,
    get_document,
    list_document_chunks,
    list_documents,
    upload_document,
)
from app.modules.documents.validation.extension import UnsupportedFileTypeError
from app.modules.documents.validation.policy import MAX_UPLOAD_SIZE_BYTES

logger = logging.getLogger("nexusai.documents")

router = APIRouter(
    prefix="/workspaces/{workspace_id}/documents",
    tags=["Documents"],
)

WorkspaceEditor = Annotated[
    WorkspaceMembership,
    Depends(require_workspace_roles("admin", "editor")),
]

WorkspaceViewer = Annotated[
    WorkspaceMembership,
    Depends(require_workspace_roles("admin", "editor", "viewer")),
]

CurrentUser = Annotated[
    AuthenticatedUser,
    Depends(get_current_user),
]

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document_endpoint(
    workspace_id: UUID,
    workspace_membership: WorkspaceEditor,
    current_user: CurrentUser,
    db: DatabaseSession,
    file: Annotated[UploadFile, File()],
) -> DocumentResponse:
    content = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)

    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File exceeds the maximum upload size",
        )

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )

    try:
        document = upload_document(
            db,
            organization_id=workspace_membership.organization_id,
            workspace_id=workspace_id,
            uploaded_by=current_user.id,
            filename=file.filename,
            file_content=content,
        )
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    document.status = "queued"
    db.commit()
    db.refresh(document)

    try:
        await enqueue_document_processing(str(document.id))
    except Exception:
        logger.exception(
            "Failed to enqueue document processing",
            extra={
                "document_id": str(document.id),
                "workspace_id": str(workspace_id),
            },
        )

        db.rollback()
        document.status = "failed"
        document.processing_error = "Processing could not be scheduled."
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The document is stored, but processing could not be queued. "
                "Contact an administrator before retrying the upload."
            ),
        ) from None

    return document


@router.get(
    "",
    response_model=DocumentListResponse,
)
def list_documents_endpoint(
    workspace_id: UUID,
    workspace_membership: WorkspaceViewer,
    db: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DocumentListResponse:
    documents, total = list_documents(
        db,
        organization_id=workspace_membership.organization_id,
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
    )

    items = [
        DocumentResponse.model_validate(document).model_copy(
            update={
                "chunk_count": count_document_chunks(
                    db,
                    document_id=document.id,
                )
            }
        )
        for document in documents
    ]
    return DocumentListResponse(items=items, total=total)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    workspace_membership: WorkspaceViewer,
    db: DatabaseSession,
) -> DocumentResponse:
    document = get_document(
        db,
        organization_id=workspace_membership.organization_id,
        workspace_id=workspace_id,
        document_id=document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return DocumentResponse.model_validate(document).model_copy(
        update={
            "chunk_count": count_document_chunks(
                db,
                document_id=document.id,
            )
        }
    )


@router.get(
    "/{document_id}/chunks",
    response_model=DocumentChunkListResponse,
)
def list_document_chunks_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    workspace_membership: WorkspaceViewer,
    db: DatabaseSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DocumentChunkListResponse:
    document = get_document(
        db,
        organization_id=workspace_membership.organization_id,
        workspace_id=workspace_id,
        document_id=document_id,
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    chunks, total = list_document_chunks(
        db,
        document_id=document_id,
        limit=limit,
        offset=offset,
    )
    return DocumentChunkListResponse(items=chunks, total=total)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    workspace_membership: WorkspaceEditor,
    db: DatabaseSession,
) -> None:
    deleted = delete_document(
        db,
        organization_id=workspace_membership.organization_id,
        workspace_id=workspace_id,
        document_id=document_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
