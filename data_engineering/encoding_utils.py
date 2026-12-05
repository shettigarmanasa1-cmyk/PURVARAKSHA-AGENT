"""
PURVARAKSHA - Shared Text Encoding Utility

Detects and validates text file encoding without
modifying original dataset files.
"""

from pathlib import Path
from charset_normalizer import from_bytes


def validate_encoding(file_path, encoding):
    """
    Check whether the entire file can be decoded
    using the specified encoding.
    """

    try:
        with open(
            file_path,
            "r",
            encoding=encoding,
            errors="strict",
            newline=""
        ) as file:

            while file.read(65536):
                pass

        return True

    except (UnicodeError, LookupError):
        return False


def detect_encoding(file_path):
    """
    Detect a usable encoding and validate the
    complete file before returning it.
    """

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    with open(file_path, "rb") as file:
        sample = file.read(65536)

    # Handle Unicode byte-order marks first.
    if sample.startswith(
        (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")
    ):
        if validate_encoding(file_path, "utf-32"):
            return "utf-32"

    if sample.startswith(
        (b"\xff\xfe", b"\xfe\xff")
    ):
        if validate_encoding(file_path, "utf-16"):
            return "utf-16"

    # Prefer UTF-8 for ordinary CSV files.
    if b"\x00" not in sample:
        if validate_encoding(file_path, "utf-8-sig"):
            return "utf-8-sig"

    # Detect alternatives using the complete file.
    raw_data = file_path.read_bytes()
    detected = from_bytes(raw_data).best()

    if detected is not None:

        encoding = detected.encoding

        if validate_encoding(file_path, encoding):
            return encoding

    raise ValueError(
        f"Unable to detect a valid encoding: {file_path}"
    )