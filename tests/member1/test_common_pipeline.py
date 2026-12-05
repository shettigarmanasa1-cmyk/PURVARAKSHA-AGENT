"""Combined tests for ingestion, column mapping and validation."""

import hashlib

import pandas as pd
import pytest

from data_engineering.ingestion import ingest_dataset
from data_engineering.column_mapper import map_columns
from data_engineering.validation import validate_dataset


def run_pipeline(path, required_columns=None, **options):

    original, ingestion_report = ingest_dataset(
        path,
        **options
    )

    mapped, mapping_report = map_columns(original)

    validation_report = validate_dataset(
        mapped,
        ingestion_report,
        required_columns=required_columns
    )

    return (
        original,
        mapped,
        ingestion_report,
        mapping_report,
        validation_report
    )


def write_csv(tmp_path, content):

    path = tmp_path / "synthetic.csv"

    path.write_text(
        content,
        encoding="utf-8"
    )

    return path


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_isolate_style_pipeline(tmp_path, extension):

    data = pd.DataFrame({
        "record_id": ["001", "002", "003"],
        "Bacteria": ["E. coli", "K. pneumoniae", "E. coli"],
        "Antibiotic": ["Amikacin", "Meropenem", "Ciprofloxacin"],
        "AST_Result": ["S", "R", "I"]
    })

    path = tmp_path / f"synthetic.{extension}"

    if extension == "csv":
        data.to_csv(path, index=False)
    else:
        data.to_excel(path, index=False)

    original, mapped, ingestion, mapping, validation = (
        run_pipeline(
            path,
            required_columns=[
                "organism",
                "antibiotic",
                "ast_result"
            ]
        )
    )

    assert len(mapped) == 3

    assert mapped["record_id"].tolist() == [
        "001", "002", "003"
    ]

    assert mapped["ast_result"].tolist() == [
        "S", "R", "I"
    ]

    assert validation["issue_count"] == 0

    assert validation["validation_status"] == (
        "STRUCTURAL_SCREEN_PASSED"
    )

    assert ingestion["dataset_type"] == "unknown"

    assert validation["analytics_approved"] is False


def test_who_glass_style_pipeline(tmp_path):

    path = write_csv(
        tmp_path,
        "PathogenName,AntibioticName,InterpretableAST,"
        "Resistant,PercentResistant\n"
        "E. coli,Amikacin,100,40,40\n"
    )

    _, mapped, _, _, validation = run_pipeline(path)

    assert list(mapped.columns) == [
        "organism",
        "antibiotic",
        "number_tested",
        "number_resistant",
        "resistance_percentage"
    ]

    assert "ast_result" not in mapped.columns
    assert "mic_value" not in mapped.columns

    assert validation["issue_count"] == 0


def test_ncdc_style_pipeline(tmp_path):

    path = write_csv(
        tmp_path,
        "organism,antibiotic,number_tested,"
        "reported_resistance_percentage\n"
        "E. coli,Amikacin,100,42.5\n"
    )

    _, mapped, _, _, validation = run_pipeline(path)

    assert "number_resistant" not in mapped.columns
    assert "resistance_percentage" not in mapped.columns

    assert float(
        mapped["reported_resistance_percentage"].iloc[0]
    ) == 42.5

    assert validation["issue_count"] == 0
    assert validation["analytics_approved"] is False


def test_icmr_susceptibility_style_pipeline(tmp_path):

    path = write_csv(
        tmp_path,
        "organism,antibiotic,number_tested,"
        "susceptibility_percentage\n"
        "E. coli,Amikacin,100,70\n"
    )

    _, mapped, _, _, validation = run_pipeline(path)

    assert "resistance_percentage" not in mapped.columns
    assert "number_resistant" not in mapped.columns

    assert float(
        mapped["susceptibility_percentage"].iloc[0]
    ) == 70

    assert validation["analytics_approved"] is False


def test_invalid_ast_after_mapping(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,AST_Result\n"
        "E. coli,Amikacin,INVALID\n"
    )

    _, _, _, _, validation = run_pipeline(path)

    assert "INVALID_AST_CATEGORY" in (
        validation["issue_counts"]
    )


def test_aggregate_mismatch_after_mapping(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,Total_Tested,"
        "Resistant,Resistance_Percentage\n"
        "E. coli,Amikacin,100,40,80\n"
    )

    _, _, _, _, validation = run_pipeline(path)

    assert "RESISTANCE_PERCENTAGE_MISMATCH" in (
        validation["issue_counts"]
    )


def test_invalid_count_after_mapping(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,Total_Tested,Resistant\n"
        "E. coli,Amikacin,100,120\n"
    )

    _, _, _, _, validation = run_pipeline(path)

    assert "RESISTANT_EXCEEDS_TESTED" in (
        validation["issue_counts"]
    )


def test_conflicting_aliases_stop_pipeline(tmp_path):

    path = write_csv(
        tmp_path,
        "organism,Bacteria,Antibiotic\n"
        "E. coli,K. pneumoniae,Amikacin\n"
    )

    with pytest.raises(
        ValueError,
        match="Conflicting aliases"
    ):

        run_pipeline(path)


def test_ambiguous_measurement_preserved(tmp_path):

    path = write_csv(
        tmp_path,
        "organism,antibiotic,value,unit\n"
        "E. coli,Amikacin,8,mg/L\n"
    )

    _, mapped, _, mapping, validation = run_pipeline(path)

    assert "mic_value" not in mapped.columns
    assert "value" in mapped.columns

    assert mapping["mapping_status"] == (
        "REVIEW_REQUIRED"
    )

    assert validation["analytics_approved"] is False


def test_censored_mic_preserved(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,MIC\n"
        "E. coli,Amikacin,<=2\n"
    )

    _, mapped, _, _, validation = run_pipeline(path)

    assert mapped["mic_value"].iloc[0] == "<=2"

    assert "MEASUREMENT_REQUIRES_REVIEW" in (
        validation["issue_counts"]
    )


def test_source_row_traceability(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,AST_Result\n"
        "E. coli,Amikacin,S\n"
        ",,\n"
        "K. pneumoniae,Meropenem,INVALID\n"
    )

    _, _, ingestion, _, validation = run_pipeline(
        path,
        delimiter=","
    )

    assert ingestion["blank_rows_skipped"] == 1

    issue = next(
        item
        for item in validation["issues"]
        if item["issue_code"] == "INVALID_AST_CATEGORY"
    )

    assert issue["record_position"] == 2

    assert issue["source_reference"][
        "source_start_line"
    ] == 4


def test_duplicate_records_preserved(tmp_path):

    path = write_csv(
        tmp_path,
        "record_id,Bacteria,Antibiotic,AST_Result\n"
        "001,E. coli,Amikacin,S\n"
        "001,E. coli,Amikacin,S\n"
    )

    original, mapped, _, _, validation = run_pipeline(path)

    assert len(original) == len(mapped) == 2

    assert validation["duplicate_group_records"] == 2

    assert validation["potential_redundant_records"] == 1

    assert validation["records_removed"] == 0


def test_missing_required_column(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic\n"
        "E. coli,Amikacin\n"
    )

    _, _, _, _, validation = run_pipeline(
        path,
        required_columns=["ast_result"]
    )

    assert validation["validation_status"] == (
        "STRUCTURAL_VALIDATION_FAILED"
    )

    assert validation["missing_required_columns"] == [
        "ast_result"
    ]


def test_original_source_and_values_unchanged(tmp_path):

    path = write_csv(
        tmp_path,
        "record_id,Bacteria,Antibiotic,AST_Result\n"
        "001,E. coli,Amikacin,S\n"
    )

    original_bytes = path.read_bytes()

    original, mapped, ingestion, mapping, validation = (
        run_pipeline(path)
    )

    assert path.read_bytes() == original_bytes

    assert ingestion["source_sha256"] == (
        hashlib.sha256(original_bytes).hexdigest()
    )

    assert validation["source_sha256"] == (
        ingestion["source_sha256"]
    )

    assert original.to_numpy().tolist() == (
        mapped.to_numpy().tolist()
    )

    assert mapping["values_modified"] == 0
    assert validation["values_modified"] == 0


def test_approval_safeguards_across_pipeline(tmp_path):

    path = write_csv(
        tmp_path,
        "Bacteria,Antibiotic,AST_Result\n"
        "E. coli,Amikacin,S\n"
    )

    _, _, ingestion, mapping, validation = run_pipeline(path)

    for report in [
        ingestion,
        mapping,
        validation
    ]:

        assert report["analytics_approved"] is False
        assert report["production_approved"] is False

        assert report["scientific_validation_status"] == (
            "NOT_ESTABLISHED"
        )

        assert report["authorization_status"] == (
            "NOT_EVALUATED"
        )
