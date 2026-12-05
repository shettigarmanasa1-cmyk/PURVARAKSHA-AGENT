"""Automated tests for common AMR dataset ingestion."""

import hashlib

import pytest
from openpyxl import Workbook

from data_engineering import ingestion
from data_engineering.ingestion import ingest_dataset


def make_csv(tmp_path, content, name="sample.csv"):

    path = tmp_path / name
    path.write_text(content, encoding="utf-8")

    return path


def make_excel(tmp_path, rows, second_sheet=False):

    path = tmp_path / "sample.xlsx"

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "AMR"

    for row in rows:
        sheet.append(row)

    if second_sheet:
        workbook.create_sheet("Additional")

    workbook.save(path)
    workbook.close()

    return path


def test_csv_ingestion(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nE. coli,Amikacin\n"
    )

    data, metadata = ingest_dataset(path)

    assert len(data) == 1
    assert metadata["column_count"] == 2
    assert metadata["file_format"] == "csv"


def test_excel_ingestion(tmp_path):

    path = make_excel(
        tmp_path,
        [
            ["organism", "antibiotic"],
            ["E. coli", "Amikacin"]
        ]
    )

    data, metadata = ingest_dataset(path)

    assert len(data) == 1
    assert metadata["file_format"] == "xlsx"
    assert metadata["worksheet"] == "AMR"


@pytest.mark.parametrize(
    "delimiter",
    [",", ";", "\t", "|"]
)
def test_supported_delimiters(tmp_path, delimiter):

    path = make_csv(
        tmp_path,
        f"organism{delimiter}antibiotic\n"
        f"E. coli{delimiter}Amikacin\n"
    )

    data, metadata = ingest_dataset(
        path,
        delimiter=delimiter
    )

    assert len(data) == 1
    assert metadata["delimiter"] == delimiter


def test_csv_identifier_preservation(tmp_path):

    path = make_csv(
        tmp_path,
        "record_id,organism\n001,E. coli\n"
    )

    data, _ = ingest_dataset(path)

    assert data["record_id"].iloc[0] == "001"


def test_excel_identifier_preservation(tmp_path):

    path = make_excel(
        tmp_path,
        [
            ["record_id", "organism"],
            ["001", "E. coli"]
        ]
    )

    data, _ = ingest_dataset(path)

    assert data["record_id"].iloc[0] == "001"


def test_literal_missing_text_preserved(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,notes\nE. coli,NA\n"
    )

    data, _ = ingest_dataset(path)

    assert data["notes"].iloc[0] == "NA"


@pytest.mark.parametrize(
    "header",
    [
        "organism,organism",
        "Organism,organism",
        "organism, organism "
    ]
)
def test_duplicate_headers(tmp_path, header):

    path = make_csv(
        tmp_path,
        header + "\nA,B\n"
    )

    with pytest.raises(ValueError, match="Duplicate"):
        ingest_dataset(path, delimiter=",")


def test_empty_header(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,\nA,B\n"
    )

    with pytest.raises(ValueError, match="Empty column"):
        ingest_dataset(path, delimiter=",")


def test_empty_file(tmp_path):

    path = make_csv(tmp_path, "")

    with pytest.raises(ValueError):
        ingest_dataset(path)


def test_header_only(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\n"
    )

    with pytest.raises(ValueError, match="no records"):
        ingest_dataset(path, delimiter=",")


def test_missing_file(tmp_path):

    with pytest.raises(ValueError, match="does not exist"):
        ingest_dataset(tmp_path / "missing.csv")


@pytest.mark.parametrize(
    "extension",
    [".pdf", ".dta", ".xls", ".txt"]
)
def test_unsupported_formats(tmp_path, extension):

    path = tmp_path / ("sample" + extension)
    path.write_text("sample", encoding="utf-8")

    with pytest.raises(ValueError, match="Only CSV"):
        ingest_dataset(path)


@pytest.mark.parametrize(
    "row",
    ["A", "A,B,C", ",,"]
)
def test_inconsistent_csv_width(tmp_path, row):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n" + row + "\n"
    )

    with pytest.raises(ValueError, match="Inconsistent CSV width"):
        ingest_dataset(path, delimiter=",")


def test_blank_row_tracking(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n,\nC,D\n"
    )

    data, metadata = ingest_dataset(
        path,
        delimiter=","
    )

    assert len(data) == 2
    assert metadata["blank_rows_skipped"] == 1

    assert [
        item["source_start_line"]
        for item in metadata["source_row_references"]
    ] == [2, 4]

    assert metadata["blank_row_references"][0][
        "source_start_line"
    ] == 3


def test_multiline_csv_provenance(tmp_path):

    path = make_csv(
        tmp_path,
        'organism,notes\nA,"line one\nline two"\nB,C\n'
    )

    data, metadata = ingest_dataset(
        path,
        delimiter=","
    )

    assert len(data) == 2

    reference = metadata["source_row_references"][0]

    assert reference["source_start_line"] == 2
    assert reference["source_end_line"] == 3


def test_html_disguised_as_csv(tmp_path):

    path = make_csv(
        tmp_path,
        "<html><body>Error</body></html>"
    )

    with pytest.raises(ValueError, match="markup"):
        ingest_dataset(path, delimiter=",")


def test_multiple_excel_sheets_require_selection(tmp_path):

    path = make_excel(
        tmp_path,
        [["organism", "antibiotic"], ["A", "B"]],
        second_sheet=True
    )

    with pytest.raises(ValueError, match="Multiple worksheets"):
        ingest_dataset(path)


def test_explicit_worksheet_selection(tmp_path):

    path = make_excel(
        tmp_path,
        [["organism", "antibiotic"], ["A", "B"]],
        second_sheet=True
    )

    data, metadata = ingest_dataset(
        path,
        worksheet="AMR"
    )

    assert len(data) == 1
    assert metadata["worksheet"] == "AMR"


def test_invalid_worksheet(tmp_path):

    path = make_excel(
        tmp_path,
        [["organism", "antibiotic"], ["A", "B"]]
    )

    with pytest.raises(ValueError, match="does not exist"):
        ingest_dataset(path, worksheet="Missing")


def test_excel_formula_rejection(tmp_path):

    path = make_excel(
        tmp_path,
        [["organism", "value"], ["A", "=1+1"]]
    )

    with pytest.raises(ValueError, match="Formula"):
        ingest_dataset(path)


def test_excel_blank_row_tracking(tmp_path):

    path = make_excel(
        tmp_path,
        [
            ["organism", "antibiotic"],
            ["A", "B"],
            [None, None],
            ["C", "D"]
        ]
    )

    data, metadata = ingest_dataset(path)

    assert len(data) == 2
    assert metadata["blank_rows_skipped"] == 1

    assert [
        item["source_row_number"]
        for item in metadata["source_row_references"]
    ] == [2, 4]


def test_original_hash_preserved(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    original = path.read_bytes()

    _, metadata = ingest_dataset(path)

    assert path.read_bytes() == original

    assert metadata["source_sha256"] == (
        hashlib.sha256(original).hexdigest()
    )

    assert metadata["original_file_unchanged"] is True


def test_approval_safeguards(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    _, metadata = ingest_dataset(path)

    assert metadata["analytics_approved"] is False
    assert metadata["production_approved"] is False
    assert metadata["dataset_type"] == "unknown"
    assert metadata["data_origin"] == "unknown"

    assert metadata["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )


def test_file_size_limit(tmp_path, monkeypatch):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_FILE_SIZE_BYTES",
        5
    )

    with pytest.raises(ValueError, match="limit"):
        ingest_dataset(path)


def test_row_limit(tmp_path, monkeypatch):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\nC,D\n"
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_ROWS",
        1
    )

    with pytest.raises(ValueError, match="limit"):
        ingest_dataset(path, delimiter=",")


def test_column_limit(tmp_path, monkeypatch):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_COLUMNS",
        1
    )

    with pytest.raises(ValueError, match="Column limit"):
        ingest_dataset(path, delimiter=",")


def test_cell_limit(tmp_path, monkeypatch):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\nC,D\n"
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_CELLS",
        3
    )

    with pytest.raises(ValueError, match="cell limit"):
        ingest_dataset(path, delimiter=",")


def test_invalid_delimiter(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    with pytest.raises(ValueError, match="Unsupported"):
        ingest_dataset(path, delimiter=":")


def test_csv_rejects_worksheet_parameter(tmp_path):

    path = make_csv(
        tmp_path,
        "organism,antibiotic\nA,B\n"
    )

    with pytest.raises(ValueError, match="only supported"):
        ingest_dataset(path, worksheet="AMR")


def test_excel_rejects_delimiter_parameter(tmp_path):

    path = make_excel(
        tmp_path,
        [["organism", "antibiotic"], ["A", "B"]]
    )

    with pytest.raises(ValueError, match="only supported"):
        ingest_dataset(path, delimiter=",")


def test_excel_expanded_size_limit(tmp_path, monkeypatch):

    path = make_excel(
        tmp_path,
        [["organism", "antibiotic"], ["A", "B"]]
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_UNCOMPRESSED_BYTES",
        1
    )

    with pytest.raises(ValueError, match="Expanded Excel"):
        ingest_dataset(path)
