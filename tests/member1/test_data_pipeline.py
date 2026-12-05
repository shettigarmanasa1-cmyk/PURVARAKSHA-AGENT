import hashlib

import pandas as pd
import pytest

from data_engineering.data_pipeline import (
    assess_dataframe,
    process_dataset,
)

from data_engineering.validation import validate_dataset


@pytest.fixture
def data():
    return pd.DataFrame([{
        "Bacteria": "E. coli",
        "Antibiotic": "AMIKACIN",
        "Total_Tested": 100,
        "Resistant": 40,
        "Resistance_Percentage": 40,
        "reporting_year": 2024,
        "reporting_frequency": "annual",
    }])


@pytest.mark.parametrize("standardize", [True, False])
@pytest.mark.parametrize("preview", [True, False])
def test_processing_options(data, standardize, preview):
    original = data.copy(deep=True)

    output, result = assess_dataframe(
        data,
        apply_standardization=standardize,
        include_preview=preview,
    )

    assert result["record_count"] == 1
    assert result["dataset_type"] == "aggregated_count_based"
    assert result["value_standardization_applied"] is standardize
    assert result["dataset_preview_generated"] is preview
    assert result["values_modified"] == (2 if standardize else 0)

    pd.testing.assert_frame_equal(original, data)


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_file_pipeline(data, tmp_path, extension):
    path = tmp_path / f"synthetic.{extension}"

    if extension == "csv":
        data.to_csv(path, index=False)
    else:
        data.to_excel(path, index=False)

    before = hashlib.sha256(path.read_bytes()).hexdigest()

    output, result = process_dataset(
        path,
        apply_standardization=True,
    )

    assert result["source_sha256"] == before
    assert result["original_file_unchanged"] is True
    assert result["completed_stages"][0] == "file_ingestion"
    assert result["preview"]["sample_records"] == []

    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


@pytest.mark.parametrize("values,code", [
    (
        {"number_tested": 100, "number_resistant": 150},
        "RESISTANT_EXCEEDS_TESTED",
    ),
    (
        {"number_tested": 100, "number_susceptible": 120},
        "SUSCEPTIBLE_EXCEEDS_TESTED",
    ),
    (
        {"number_tested": 100, "number_intermediate": 110},
        "INTERMEDIATE_EXCEEDS_TESTED",
    ),
    (
        {
            "number_tested": 100,
            "number_resistant": 40,
            "number_susceptible": 60,
            "number_intermediate": 20,
        },
        "AST_COUNTS_EXCEED_TESTED",
    ),
    (
        {
            "number_tested": 0,
            "number_resistant": 0,
            "resistance_percentage": 40,
        },
        "PERCENTAGE_WITH_ZERO_DENOMINATOR",
    ),
])
def test_impossible_counts(values, code):
    data = pd.DataFrame([values])

    result = validate_dataset(data)

    assert result["validation_status"] == "STRUCTURAL_VALIDATION_FAILED"

    assert any(
        item["issue_code"] == code
        and item["severity"] == "ERROR"
        for item in result["issues"]
    )


def test_invalid_pipeline(data):
    output, result = assess_dataframe(
        data.assign(Resistant=150)
    )

    assert result["pipeline_status"] == "STRUCTURAL_VALIDATION_FAILED"
    assert result["suitability"]["structural_candidates"] == []


def test_required_column_blocking(data):
    output, result = assess_dataframe(
        data,
        required_columns=["laboratory_id"],
    )

    assert result["quality"]["error_count"] > 0
    assert result["suitability"]["structural_candidates"] == []


def test_candidate_summary_consistency(data):
    output, result = assess_dataframe(data)

    suitability = result["suitability"]

    expected = {
        item["analysis_type"]
        for item in suitability["assessments"]
        if item["structural_candidate"]
    }

    assert set(suitability["structural_candidates"]) == expected
    assert suitability["total_analyses"] == 17


def test_approval_safeguards(data):
    output, result = assess_dataframe(data)

    for key in (
        "analytics_approved",
        "production_approved",
        "backend_compatibility_verified",
        "individual_patient_prediction_eligible",
    ):
        assert result[key] is False

    assert result["available_analyses"] == []
    assert result["approved_analyses"] == []
    assert result["models_executed"] == 0
    assert result["records_removed"] == 0


@pytest.mark.parametrize("value", [None, [], {}, "invalid"])
def test_invalid_dataframe(value):
    with pytest.raises(TypeError):
        assess_dataframe(value)
