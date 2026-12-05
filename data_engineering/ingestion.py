"""Common local ingestion for single-table AMR datasets."""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from data_engineering.encoding_utils import detect_encoding


SUPPORTED_FORMATS = {".csv", ".xlsx"}

MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
MAX_ROWS = 250_000
MAX_COLUMNS = 500
MAX_CELLS = 2_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_headers(headers):

    require(bool(headers), "No column headers found")

    require(
        len(headers) <= MAX_COLUMNS,
        "Column limit exceeded"
    )

    require(
        all(isinstance(value, str) for value in headers),
        "Column headers must be text"
    )

    normalized = [
        value.strip().casefold()
        for value in headers
    ]

    require(
        all(normalized),
        "Empty column header detected"
    )

    require(
        len(normalized) == len(set(normalized)),
        "Duplicate column headers detected"
    )

    return headers


def validate_dimensions(row_count, column_count):

    require(
        row_count <= MAX_ROWS,
        "Row limit exceeded"
    )

    require(
        row_count * column_count <= MAX_CELLS,
        "Dataset cell limit exceeded"
    )


def read_csv_table(raw, encoding, delimiter=None):

    text = raw.decode(encoding, errors="strict")

    text = text.removeprefix("\ufeff")

    require(
        "\x00" not in text,
        "Unexpected null character in CSV"
    )

    prefix = text.lstrip().casefold()[:200]

    require(
        not prefix.startswith(("<html", "<!doctype", "<?xml")),
        "File appears to contain markup instead of CSV"
    )

    if delimiter is None:

        try:
            delimiter = csv.Sniffer().sniff(
                text[:65536],
                delimiters=",;\t|"
            ).delimiter

        except csv.Error as error:
            raise ValueError(
                "Unable to determine CSV delimiter"
            ) from error

    require(
        delimiter in {",", ";", "\t", "|"},
        "Unsupported CSV delimiter"
    )

    reader = csv.reader(
        io.StringIO(text, newline=""),
        delimiter=delimiter,
        strict=True
    )

    headers = next(reader, None)

    require(headers is not None, "Empty CSV file")

    headers = validate_headers(headers)

    require(
        len(headers) >= 2,
        "Expected a multi-column dataset"
    )

    records = []
    blank_rows = 0
    source_row_references = []
    blank_row_references = []

    previous_line = reader.line_num

    for record_number, row in enumerate(reader, start=2):

        start_line = previous_line + 1
        end_line = reader.line_num
        previous_line = end_line

        reference = {
            "source_record_number": record_number,
            "source_start_line": start_line,
            "source_end_line": end_line,
        }

        require(
            record_number <= MAX_ROWS + 1,
            "CSV record limit exceeded"
        )

        if row:
            require(
                len(row) == len(headers),
                f"Inconsistent CSV width near line {reader.line_num}"
            )

        if not row or all(
            not value.strip() for value in row
        ):
            blank_rows += 1
            blank_row_references.append(reference)
            continue

        source_row_references.append(reference)

        validate_dimensions(
            len(records) + 1,
            len(headers)
        )

        records.append(row)

    require(
        bool(records),
        "Dataset contains headers but no records"
    )

    return (
        pd.DataFrame(records, columns=headers),
        {
            "encoding": encoding,
            "delimiter": delimiter,
            "worksheet": None,
            "blank_rows_skipped": blank_rows,
            "source_row_references": source_row_references,
            "blank_row_references": blank_row_references,
        }
    )


def read_excel_table(raw, worksheet=None):

    with zipfile.ZipFile(io.BytesIO(raw)) as archive:

        expanded_size = sum(
            item.file_size
            for item in archive.infolist()
        )

        require(
            expanded_size <= MAX_UNCOMPRESSED_BYTES,
            "Expanded Excel workbook exceeds size limit"
        )

    workbook = load_workbook(
        io.BytesIO(raw),
        read_only=True,
        data_only=False,
        keep_links=False
    )

    try:

        available = workbook.sheetnames

        require(
            bool(available),
            "Workbook contains no worksheets"
        )

        if worksheet is None:

            require(
                len(available) == 1,
                "Multiple worksheets found. Select one explicitly."
            )

            worksheet = available[0]

        require(
            worksheet in available,
            "Requested worksheet does not exist"
        )

        sheet = workbook[worksheet]

        require(
            sheet.max_column is not None
            and sheet.max_column <= MAX_COLUMNS,
            "Unknown or excessive worksheet width"
        )

        require(
            sheet.max_row is not None
            and sheet.max_row <= MAX_ROWS + 1,
            "Unknown or excessive worksheet length"
        )

        validate_dimensions(
            sheet.max_row,
            sheet.max_column
        )

        iterator = sheet.iter_rows()

        first_row = next(iterator, None)

        require(
            first_row is not None,
            "Empty worksheet"
        )

        require(
            all(
                cell.data_type not in {"f", "e"}
                for cell in first_row
            ),
            "Formula or error found in headers"
        )

        headers = validate_headers([
            cell.value for cell in first_row
        ])

        require(
            len(headers) >= 2,
            "Expected a multi-column dataset"
        )

        records = []
        blank_rows = 0
        source_row_references = []
        blank_row_references = []

        for row_number, row in enumerate(iterator, start=2):

            reference = {
                "source_worksheet": worksheet,
                "source_row_number": row_number,
            }

            require(
                row_number <= MAX_ROWS + 1,
                "Worksheet row limit exceeded"
            )

            require(
                all(
                    cell.data_type not in {"f", "e"}
                    for cell in row
                ),
                "Formula or Excel error cell requires review"
            )

            values = [
                cell.value for cell in row
            ]

            if all(
                value is None
                or (
                    isinstance(value, str)
                    and not value.strip()
                )
                for value in values
            ):
                blank_rows += 1
                blank_row_references.append(reference)
                continue

            source_row_references.append(reference)

            require(
                len(values) == len(headers),
                "Inconsistent worksheet width"
            )

            validate_dimensions(
                len(records) + 1,
                len(headers)
            )

            records.append(values)

        require(
            bool(records),
            "Worksheet contains headers but no records"
        )

        return (
            pd.DataFrame(
                records,
                columns=headers,
                dtype=object
            ),
            {
                "encoding": None,
                "delimiter": None,
                "worksheet": worksheet,
                "available_worksheets": available,
                "blank_rows_skipped": blank_rows,
                "source_row_references": source_row_references,
                "blank_row_references": blank_row_references,
            }
        )

    finally:
        workbook.close()


def ingest_dataset(
    file_path,
    *,
    worksheet=None,
    delimiter=None
):

    path = Path(file_path)

    require(
        path.is_file(),
        "Dataset file does not exist"
    )

    extension = path.suffix.casefold()

    require(
        extension in SUPPORTED_FORMATS,
        "Only CSV and XLSX files are supported"
    )

    require(
        0 < path.stat().st_size <= MAX_FILE_SIZE_BYTES,
        "Dataset is empty or exceeds the 20 MB limit"
    )

    raw = path.read_bytes()

    require(
        0 < len(raw) <= MAX_FILE_SIZE_BYTES,
        "Dataset size changed or exceeds limit"
    )

    original_hash = hashlib.sha256(raw).hexdigest()

    if extension == ".csv":

        require(
            worksheet is None,
            "Worksheet selection is only supported for Excel"
        )

        encoding = detect_encoding(path)

        require(
            isinstance(encoding, str) and bool(encoding),
            "Unable to verify CSV encoding"
        )

        data, details = read_csv_table(
            raw,
            encoding,
            delimiter
        )

    else:

        require(
            delimiter is None,
            "Delimiter selection is only supported for CSV"
        )

        data, details = read_excel_table(
            raw,
            worksheet
        )

    require(
        path.stat().st_size == len(raw),
        "Original dataset size changed during ingestion"
    )

    final_hasher = hashlib.sha256()

    with path.open("rb") as source:

        for chunk in iter(
            lambda: source.read(1024 * 1024),
            b""
        ):
            final_hasher.update(chunk)

    final_hash = final_hasher.hexdigest()

    require(
        len(details["source_row_references"]) == len(data),
        "Source row reference count mismatch"
    )

    require(
        len(details["blank_row_references"])
        == details["blank_rows_skipped"],
        "Blank row reference count mismatch"
    )

    require(
        original_hash == final_hash,
        "Original dataset changed during ingestion"
    )

    metadata = {
        "source_file": path.name,
        "source_sha256": original_hash,
        "file_format": extension.removeprefix("."),
        "file_size_bytes": len(raw),
        "record_count": len(data),
        "column_count": len(data.columns),
        "columns": list(data.columns),
        "ingestion_status": "STRUCTURAL_READ_COMPLETED",
        "dataset_type": "unknown",
        "data_origin": "unknown",
        "authorization_status": "NOT_EVALUATED",
        "scientific_validation_status": "NOT_ESTABLISHED",
        "production_approved": False,
        "analytics_approved": False,
        "original_file_unchanged": True,
        "source_row_tracking": True,
        "raw_values_modified": False,
        **details
    }

    return data, metadata


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--file", required=True)
    parser.add_argument("--worksheet")
    parser.add_argument("--delimiter")

    args = parser.parse_args()

    _, metadata = ingest_dataset(
        args.file,
        worksheet=args.worksheet,
        delimiter=args.delimiter
    )

    summary = {
        key: value
        for key, value in metadata.items()
        if key not in {
            "source_row_references",
            "blank_row_references",
        }
    }

    print(json.dumps(summary, indent=2))

    print("\nCOMMON INGESTION COMPLETED")
    print("No patient-level records displayed.")
    print("No analytical approval granted.")


if __name__ == "__main__":
    main()
