def validate_txt_content(file_content: bytes) -> None:
    if not file_content:
        raise ValueError("File content cannot be empty")

    if b"\x00" in file_content:
        raise ValueError("TXT file contains invalid null bytes")

    try:
        file_content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("TXT file must contain valid UTF-8 text") from exc
