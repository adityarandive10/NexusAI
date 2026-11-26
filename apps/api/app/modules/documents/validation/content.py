PDF_SIGNATURE = b"%PDF-"


def validate_pdf_content(file_content: bytes) -> None:
    if not file_content:
        raise ValueError("File content cannot be empty")

    if not file_content.startswith(PDF_SIGNATURE):
        raise ValueError("File content is not a valid PDF signature")
