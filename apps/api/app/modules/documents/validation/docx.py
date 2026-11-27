from io import BytesIO
from zipfile import BadZipFile, ZipFile

REQUIRED_DOCX_FILES = {
    "[Content_Types].xml",
    "word/document.xml",
}
MAX_DOCX_ENTRIES = 2_000
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024


def validate_docx_content(file_content: bytes) -> None:
    if not file_content:
        raise ValueError("File content cannot be empty")

    try:
        with ZipFile(BytesIO(file_content)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_DOCX_ENTRIES:
                raise ValueError("DOCX archive contains too many files")
            if sum(entry.file_size for entry in entries) > MAX_DOCX_UNCOMPRESSED_BYTES:
                raise ValueError("DOCX archive expands beyond the allowed size")

            file_names = {entry.filename for entry in entries}

            if not REQUIRED_DOCX_FILES.issubset(file_names):
                raise ValueError("File is missing required DOCX components")

    except BadZipFile as error:
        raise ValueError("File is not a valid DOCX archive") from error
