import re
from io import BytesIO

from docx import Document as WordDocument
from pypdf import PdfReader


def extract_document_text(file_extension: str, file_content: bytes) -> str:
    if file_extension == ".txt":
        text = file_content.decode("utf-8-sig")

    elif file_extension == ".docx":
        document = WordDocument(BytesIO(file_content))

        paragraphs = [paragraph.text for paragraph in document.paragraphs]

        tables = [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]

        text = "\n".join(
            part for part in (*paragraphs, *tables) if part
        )

    elif file_extension == ".pdf":
        reader = PdfReader(BytesIO(file_content), strict=False)

        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs cannot be processed")

        text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    else:
        raise ValueError("Unsupported document format")

    # 1. Normalize all line endings to \n
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 2. Normalize spaces and tabs and clean each line
    normalized_text = "\n".join(
        re.sub(r"[ \t]+", " ", line).strip()
        for line in text.splitlines()
    ).strip()

    # 3. Reduce excessive blank lines
    normalized_text = re.sub(r"\n{3,}", "\n\n", normalized_text)

    # 4. Reject documents with no readable text
    if not normalized_text:
        raise ValueError("No readable text was found in the document")

    return normalized_text
