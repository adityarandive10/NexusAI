from app.modules.documents.validation.txt import validate_txt_content

from app.modules.documents.validation.content import validate_pdf_content
from app.modules.documents.validation.docx import validate_docx_content
from app.modules.documents.validation.extension import validate_file_extension
from app.modules.documents.validation.filename import validate_filename
from app.modules.documents.validation.size import validate_file_size


def validate_upload(filename: str, file_content: bytes) -> str:
    validate_filename(filename)

    validate_file_size(len(file_content))

    extension = validate_file_extension(filename)

    if extension == ".pdf":
        validate_pdf_content(file_content)

    elif extension == ".docx":
        validate_docx_content(file_content)

    elif extension == ".txt":
        validate_txt_content(file_content)

    return extension
