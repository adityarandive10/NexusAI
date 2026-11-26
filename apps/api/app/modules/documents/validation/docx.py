from io import BytesIO
from zipfile import BadZipFile, ZipFile

REQUIRED_DOCX_FILES = {
    "[Content_Types].xml",
    "word/document.xml",
}


def validate_docx_content(file_content: bytes) -> None:
    if not file_content:
        raise ValueError("File content cannot be empty")

    try:
        with ZipFile(BytesIO(file_content)) as archive:
            file_names = set(archive.namelist())

            if not REQUIRED_DOCX_FILES.issubset(file_names):
                raise ValueError("File is missing required DOCX components")

    except BadZipFile as error:
        raise ValueError("File is not a valid DOCX archive") from error
