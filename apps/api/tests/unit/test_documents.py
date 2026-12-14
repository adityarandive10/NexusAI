import asyncio
import zipfile
from datetime import UTC, datetime
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from docx import Document as WordDocument
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.errors import PdfStreamError
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.core.config import EMBEDDING_DIMENSIONS
from app.core.exceptions import register_exception_handlers
from app.db.session import get_db
from app.jobs.tasks import process_document
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.documents import router as document_routes
from app.modules.documents.processing import extract_document_text
from app.modules.documents.validation.policy import MAX_UPLOAD_SIZE_BYTES
from app.storage.base import StorageProvider


class StaticEmbeddingService:
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * EMBEDDING_DIMENSIONS for _ in texts]


class StaticSession:
    def __init__(self, membership) -> None:
        self.membership = membership
        self.added = []
        self.commits = 0

    def scalar(self, _statement):
        return self.membership

    def add(self, value) -> None:
        self.added.append(value)

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, _value) -> None:
        return None

    def rollback(self) -> None:
        return None

    def delete(self, _value) -> None:
        return None


@pytest.fixture
def document_context():
    workspace_id = uuid4()
    organization_id = uuid4()
    user = AuthenticatedUser(
        id=uuid4(),
        email="user@example.com",
        full_name="User",
        issuer="https://issuer.example.com/",
        subject="subject",
    )
    membership = SimpleNamespace(
        organization_id=organization_id,
        workspace_id=workspace_id,
        role="admin",
    )
    db = StaticSession(membership)

    test_app = FastAPI()
    register_exception_handlers(test_app)
    test_app.include_router(document_routes.router, prefix="/api/v1")
    test_app.dependency_overrides[get_db] = lambda: db
    test_app.dependency_overrides[get_current_user] = lambda: user

    with TestClient(test_app) as client:
        yield client, workspace_id, organization_id, user, db


def make_document(workspace_id, organization_id, user_id):
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        workspace_id=workspace_id,
        uploaded_by=user_id,
        original_filename="notes.txt",
        file_extension=".txt",
        content_type="text/plain",
        size_bytes=12,
        status="uploaded",
        processing_error=None,
        created_at=now,
        updated_at=now,
        processed_at=None,
    )


def test_upload_stores_file_metadata_and_returns_queued_status(
    document_context,
    monkeypatch,
):
    client, workspace_id, organization_id, user, db = document_context
    document = make_document(workspace_id, organization_id, user.id)
    received = {}

    def save_document(_db, **kwargs):
        received.update(kwargs)
        return document

    async def enqueue(_document_id):
        return 17

    monkeypatch.setattr(document_routes, "upload_document", save_document)
    monkeypatch.setattr(document_routes, "enqueue_document_processing", enqueue)

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents",
        headers={"Authorization": "Bearer test-token"},
        files={"file": ("notes.txt", b"real document text", "text/plain")},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "queued"
    assert response.json()["original_filename"] == "notes.txt"
    assert received == {
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "uploaded_by": user.id,
        "filename": "notes.txt",
        "file_content": b"real document text",
    }
    assert db.commits == 1


def test_upload_marks_document_failed_when_processing_cannot_be_queued(
    document_context,
    monkeypatch,
):
    client, workspace_id, organization_id, user, db = document_context
    document = make_document(workspace_id, organization_id, user.id)

    monkeypatch.setattr(
        document_routes,
        "upload_document",
        lambda _db, **_kwargs: document,
    )

    async def fail_to_enqueue(_document_id):
        raise RuntimeError("queue unavailable")

    monkeypatch.setattr(
        document_routes,
        "enqueue_document_processing",
        fail_to_enqueue,
    )

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents",
        headers={"Authorization": "Bearer test-token"},
        files={"file": ("notes.txt", b"document text", "text/plain")},
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert document.status == "failed"
    assert document.processing_error == "Processing could not be scheduled."
    assert db.commits == 2


@pytest.mark.parametrize(
    ("filename", "content", "expected_status", "expected_code"),
    [
        ("notes.exe", b"not a document", 415, "UNSUPPORTED_FILE_TYPE"),
        ("notes.pdf", b"not a PDF", 422, "VALIDATION_ERROR"),
        ("empty.txt", b"", 422, "VALIDATION_ERROR"),
    ],
)
def test_upload_rejects_unsupported_or_invalid_files(
    document_context,
    filename,
    content,
    expected_status,
    expected_code,
):
    client, workspace_id, *_ = document_context

    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents",
        headers={"Authorization": "Bearer test-token"},
        files={"file": (filename, content, "application/octet-stream")},
    )

    assert response.status_code == expected_status
    assert response.json()["error"]["code"] == expected_code
    assert response.json()["error"]["message"]


def test_upload_rejects_files_over_the_limit(document_context):
    client, workspace_id, *_ = document_context
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents",
        headers={"Authorization": "Bearer test-token"},
        files={
            "file": (
                "oversized.txt",
                b"x" * (MAX_UPLOAD_SIZE_BYTES + 1),
                "text/plain",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_list_returns_documents_scoped_to_workspace(
    document_context,
    monkeypatch,
):
    client, workspace_id, organization_id, user, _db = document_context
    expected = make_document(workspace_id, organization_id, user.id)
    arguments = {}

    def list_workspace_documents(_db, **kwargs):
        arguments.update(kwargs)
        return [expected], 1

    monkeypatch.setattr(document_routes, "list_documents", list_workspace_documents)
    monkeypatch.setattr(
        document_routes, "count_document_chunks", lambda _db, **_kwargs: 0
    )
    response = client.get(
        f"/api/v1/workspaces/{workspace_id}/documents",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(expected.id)
    assert arguments["workspace_id"] == workspace_id
    assert arguments["organization_id"] == organization_id


def test_document_endpoint_requires_authentication(document_context):
    client, workspace_id, *_ = document_context
    client.app.dependency_overrides.pop(get_current_user)

    response = client.get(
        f"/api/v1/workspaces/{workspace_id}/documents",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_chunk_endpoint_is_workspace_scoped_and_paginated(
    document_context,
    monkeypatch,
):
    client, workspace_id, organization_id, user, _db = document_context
    document = make_document(workspace_id, organization_id, user.id)
    chunk = SimpleNamespace(
        id=uuid4(),
        document_id=document.id,
        chunk_index=0,
        content="Ordered chunk",
        created_at=datetime.now(UTC),
    )

    monkeypatch.setattr(
        document_routes, "get_document", lambda *_args, **_kwargs: document
    )
    monkeypatch.setattr(
        document_routes,
        "list_document_chunks",
        lambda *_args, **kwargs: ([chunk], 1),
    )

    response = client.get(
        f"/api/v1/workspaces/{workspace_id}/documents/{document.id}/chunks"
        "?limit=10&offset=0",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["chunk_index"] == 0
    assert response.json()["items"][0]["content"] == "Ordered chunk"


def test_chunk_endpoint_rejects_cross_workspace_document(
    document_context,
    monkeypatch,
):
    client, workspace_id, *_ = document_context
    monkeypatch.setattr(document_routes, "get_document", lambda *_args, **_kwargs: None)

    response = client.get(
        f"/api/v1/workspaces/{workspace_id}/documents/{uuid4()}/chunks",
        headers={"Authorization": "Bearer test-token"},
    )

    assert response.status_code == 404


def test_text_and_docx_documents_are_extracted():
    assert extract_document_text(".txt", b"\xef\xbb\xbfHello\nworld") == "Hello\nworld"

    buffer = BytesIO()
    word_document = WordDocument()
    word_document.add_paragraph("Project notes")
    word_document.add_table(rows=1, cols=1).cell(0, 0).text = "Table content"
    word_document.save(buffer)

    extracted = extract_document_text(".docx", buffer.getvalue())

    assert "Project notes" in extracted
    assert "Table content" in extracted


def test_pdf_extraction_uses_page_text():
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=100)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {NameObject("/F1"): writer._add_object(font)}
            )
        }
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 50 Td (PDF body) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    buffer = BytesIO()
    writer.write(buffer)

    assert extract_document_text(".pdf", buffer.getvalue()) == "PDF body"


def test_extraction_fails_for_encrypted_or_textless_files(monkeypatch):
    class EncryptedReader:
        def __init__(self, _file, strict):
            self.is_encrypted = True
            self.pages = []
            assert strict is False

    monkeypatch.setattr(
        "app.modules.documents.processing.PdfReader",
        EncryptedReader,
    )
    with pytest.raises(ValueError, match="Password-protected"):
        extract_document_text(".pdf", b"%PDF-1.7")

    with pytest.raises(ValueError, match="No readable text"):
        extract_document_text(".txt", b"  \n ")


def test_extraction_rejects_empty_and_invalid_utf8_text_files():
    with pytest.raises(ValueError, match="No readable text"):
        extract_document_text(".txt", b"")

    with pytest.raises(UnicodeDecodeError):
        extract_document_text(".txt", b"\xff\xfe\xfa")


def test_extraction_rejects_malformed_docx_and_pdf_files():
    with pytest.raises(zipfile.BadZipFile):
        extract_document_text(".docx", b"not a DOCX archive")

    with pytest.raises(PdfStreamError):
        extract_document_text(".pdf", b"not a PDF file")


def test_extraction_rejects_unsupported_extensions_and_empty_pdf_pages():
    with pytest.raises(ValueError, match="Unsupported document format"):
        extract_document_text(".rtf", b"plain text")

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=100)
    buffer = BytesIO()
    writer.write(buffer)

    with pytest.raises(ValueError, match="No readable text"):
        extract_document_text(".pdf", buffer.getvalue())


def test_extraction_normalizes_excess_whitespace_and_preserves_unicode():
    extracted = extract_document_text(
        ".txt",
        "  Café\t東京  \r\n\r\n\r\n Ελληνικά  ".encode(),
    )

    assert extracted == "Café 東京\n\nΕλληνικά"


def test_upload_service_removes_stored_file_if_database_commit_fails(
    monkeypatch,
):
    class MemoryStorage(StorageProvider):
        def __init__(self):
            self.uploaded = []
            self.deleted = []

        def upload(self, file_content, storage_key, content_type):
            self.uploaded.append((file_content, storage_key, content_type))

        def download(self, storage_key):
            raise NotImplementedError

        def delete(self, storage_key):
            self.deleted.append(storage_key)

        def exists(self, storage_key):
            return False

    storage = MemoryStorage()

    class FailingSession(StaticSession):
        def commit(self):
            raise RuntimeError("database unavailable")

    session = FailingSession(None)
    monkeypatch.setattr(
        "app.modules.documents.service.get_storage_provider",
        lambda: storage,
    )

    from app.modules.documents.service import upload_document

    with pytest.raises(RuntimeError, match="database unavailable"):
        upload_document(
            session,
            organization_id=uuid4(),
            workspace_id=uuid4(),
            uploaded_by=uuid4(),
            filename="notes.txt",
            file_content=b"document text",
        )

    assert len(storage.uploaded) == 1
    assert storage.deleted == [storage.uploaded[0][1]]


def test_upload_service_stores_file_and_persists_metadata(monkeypatch):
    class MemoryStorage(StorageProvider):
        def __init__(self):
            self.uploaded = []

        def upload(self, file_content, storage_key, content_type):
            self.uploaded.append((file_content, storage_key, content_type))

        def download(self, storage_key):
            raise NotImplementedError

        def delete(self, storage_key):
            raise NotImplementedError

        def exists(self, storage_key):
            return False

    storage = MemoryStorage()
    session = StaticSession(None)
    monkeypatch.setattr(
        "app.modules.documents.service.get_storage_provider",
        lambda: storage,
    )

    from app.modules.documents.service import upload_document

    organization_id = uuid4()
    workspace_id = uuid4()
    user_id = uuid4()
    document = upload_document(
        session,
        organization_id=organization_id,
        workspace_id=workspace_id,
        uploaded_by=user_id,
        filename="notes.txt",
        file_content=b"document text",
    )

    assert session.added == [document]
    assert session.commits == 1
    assert document.organization_id == organization_id
    assert document.workspace_id == workspace_id
    assert document.uploaded_by == user_id
    assert document.original_filename == "notes.txt"
    assert document.file_extension == ".txt"
    assert document.size_bytes == len(b"document text")
    assert document.status == "uploaded"
    assert storage.uploaded[0][0] == b"document text"


def test_document_list_query_filters_by_organization_and_workspace():
    class QuerySession:
        def __init__(self):
            self.statements = []

        def scalar(self, statement):
            self.statements.append(statement)
            return 0

        def scalars(self, statement):
            self.statements.append(statement)
            return SimpleNamespace(all=list)

    from app.modules.documents.service import list_documents

    organization_id = uuid4()
    workspace_id = uuid4()
    session = QuerySession()

    documents, total = list_documents(
        session,
        organization_id=organization_id,
        workspace_id=workspace_id,
    )

    assert documents == []
    assert total == 0
    assert len(session.statements) == 2
    for statement in session.statements:
        assert organization_id in statement.compile().params.values()
        assert workspace_id in statement.compile().params.values()


@pytest.mark.parametrize(
    ("extractor_result", "extractor_error", "expected_status"),
    [
        ("extracted words", None, "completed"),
        (None, ValueError("unreadable file"), "failed"),
    ],
)
def test_processing_persists_extracted_text_or_failure(
    monkeypatch,
    extractor_result,
    extractor_error,
    expected_status,
):
    document = SimpleNamespace(
        id=uuid4(),
        storage_key="organizations/workspace/document.txt",
        file_extension=".txt",
        status="queued",
        processing_error=None,
        extracted_text=None,
        processed_at=None,
    )

    class ProcessingSession:
        def __init__(self):
            self.commits = 0
            self.rollbacks = 0
            self.closed = False

        def get(self, _model, _document_id):
            return document

        def scalar(self, _statement):
            return document

        def commit(self):
            self.commits += 1

        def rollback(self):
            self.rollbacks += 1

        def execute(self, _statement):
            return None

        def add_all(self, _records):
            return None

        def flush(self):
            return None

        def close(self):
            self.closed = True

    class MemoryStorage:
        def download(self, _storage_key):
            return b"document contents"

    session = ProcessingSession()
    monkeypatch.setattr(
        "app.jobs.tasks.get_session_factory",
        lambda: lambda: session,
    )
    monkeypatch.setattr(
        "app.jobs.tasks.get_storage_provider",
        lambda: MemoryStorage(),
    )

    def extract(_extension, _content):
        if extractor_error is not None:
            raise extractor_error
        return extractor_result

    monkeypatch.setattr(
        "app.jobs.tasks.extract_document_text",
        extract,
    )
    monkeypatch.setattr(
        "app.jobs.tasks.create_embedding_service",
        lambda: StaticEmbeddingService(),
    )

    if extractor_error is None:
        asyncio.run(process_document.func(str(document.id)))
        assert document.extracted_text == extractor_result
        assert document.processed_at is not None
    else:
        with pytest.raises(ValueError, match="unreadable file"):
            asyncio.run(process_document.func(str(document.id)))
        assert document.processing_error
        assert document.extracted_text is None

    assert document.status == expected_status
    assert session.commits == 2
    assert session.closed


def test_processing_marks_document_failed_when_chunk_persistence_fails(monkeypatch):
    document = SimpleNamespace(
        id=uuid4(),
        storage_key="organizations/workspace/document.txt",
        file_extension=".txt",
        status="queued",
        processing_error=None,
        extracted_text=None,
        processed_at=None,
    )

    class ProcessingSession:
        def __init__(self):
            self.commits = 0
            self.closed = False

        def get(self, _model, _document_id):
            return document

        def scalar(self, _statement):
            return document

        def commit(self):
            self.commits += 1

        def rollback(self):
            return None

        def close(self):
            self.closed = True

    class MemoryStorage:
        def download(self, _storage_key):
            return b"document contents"

    session = ProcessingSession()
    monkeypatch.setattr(
        "app.jobs.tasks.get_session_factory",
        lambda: lambda: session,
    )
    monkeypatch.setattr(
        "app.jobs.tasks.get_storage_provider",
        lambda: MemoryStorage(),
    )
    monkeypatch.setattr(
        "app.jobs.tasks.extract_document_text",
        lambda _extension, _content: "extracted words",
    )
    monkeypatch.setattr(
        "app.jobs.tasks.create_embedding_service",
        lambda: StaticEmbeddingService(),
    )

    def fail_chunks(**_kwargs):
        raise RuntimeError("database write failed")

    monkeypatch.setattr(
        "app.jobs.tasks.persist_embedded_document_chunks",
        fail_chunks,
    )

    with pytest.raises(RuntimeError, match="database write failed"):
        asyncio.run(process_document.func(str(document.id)))

    assert document.status == "failed"
    assert document.processing_error == (
        "Document chunking, embedding, or persistence failed."
    )
    assert session.closed


def test_processing_handles_document_deleted_during_processing(monkeypatch):
    document_id = uuid4()

    class ProcessingSession:
        closed = False

        def get(self, _model, _document_id):
            return None

        def scalar(self, _statement):
            return SimpleNamespace(
                id=document_id,
                storage_key="organizations/workspace/document.txt",
                file_extension=".txt",
                status="queued",
                processing_error=None,
            )

        def commit(self):
            return None

        def rollback(self):
            return None

        def close(self):
            self.closed = True

    class MemoryStorage:
        def download(self, _storage_key):
            return b"document contents"

    session = ProcessingSession()
    monkeypatch.setattr(
        "app.jobs.tasks.get_session_factory",
        lambda: lambda: session,
    )
    monkeypatch.setattr(
        "app.jobs.tasks.get_storage_provider",
        lambda: MemoryStorage(),
    )
    monkeypatch.setattr(
        "app.jobs.tasks.extract_document_text",
        lambda _extension, _content: "extracted words",
    )

    with pytest.raises(ValueError, match="removed during processing"):
        asyncio.run(process_document.func(str(document_id)))

    assert session.closed
