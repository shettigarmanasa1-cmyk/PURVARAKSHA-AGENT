"""Automated tests for dataset-level integration safeguards."""

import pandas as pd
import pytest

from data_engineering.dataset_guard import assess_dataset_guard


@pytest.fixture
def valid_metadata():
    return {
        "is_synthetic": True,
        "aggregation_level": "aggregate",
        "counts_are_exact": True,
        "period_semantics": "month_start",
        "non_overlapping_populations": True,
    }


@pytest.fixture
def valid_data():
    return pd.DataFrame([
        {
            "period": "2023-01-01",
            "organism": "Escherichia coli",
            "antibiotic": "Amikacin",
            "location": "Synthetic Demo Region",
            "number_tested": 100,
            "number_resistant": 30,
            "number_intermediate": 10,
            "number_susceptible": 60,
            "breakpoint_standard": "CLSI",
            "specimen": "Blood",
            "reporting_frequency": "monthly",
            "population_scope": "Synthetic surveillance population",
        },
        {
            "period": "2023-02-01",
            "organism": "Escherichia coli",
            "antibiotic": "Amikacin",
            "location": "Synthetic Demo Region",
            "number_tested": 120,
            "number_resistant": 40,
            "number_intermediate": 10,
            "number_susceptible": 70,
            "breakpoint_standard": "CLSI",
            "specimen": "Blood",
            "reporting_frequency": "monthly",
            "population_scope": "Synthetic surveillance population",
        },
    ])


def assert_blocked(result, reason):
    assert result["guard_status"] == "BLOCKED"
    assert result["synthetic_payload_candidate"] is False
    assert reason in result["blocking_reasons"]


def test_valid_synthetic_dataset(valid_data, valid_metadata):
    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert result["guard_status"] == "SYNTHETIC_PAYLOAD_CANDIDATE"
    assert result["synthetic_payload_candidate"] is True
    assert result["blocking_reasons"] == []
    assert result["total_records"] == 2


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("is_synthetic", False, "REAL_DATA_REVIEW_REQUIRED"),
        ("is_synthetic", "true", "REAL_DATA_REVIEW_REQUIRED"),
        ("aggregation_level", "isolate", "AGGREGATION_NOT_ESTABLISHED"),
        ("counts_are_exact", False, "EXACT_COUNTS_NOT_ESTABLISHED"),
        ("period_semantics", "unknown", "PERIOD_SEMANTICS_NOT_ESTABLISHED"),
        ("non_overlapping_populations", False, "POPULATION_OVERLAP_NOT_RESOLVED"),
    ],
)
def test_invalid_metadata(
    valid_data, valid_metadata, field, value, reason
):
    valid_metadata[field] = value

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, reason)


@pytest.mark.parametrize(
    "field,reason",
    [
        ("is_synthetic", "REAL_DATA_REVIEW_REQUIRED"),
        ("aggregation_level", "AGGREGATION_NOT_ESTABLISHED"),
        ("counts_are_exact", "EXACT_COUNTS_NOT_ESTABLISHED"),
        ("period_semantics", "PERIOD_SEMANTICS_NOT_ESTABLISHED"),
        ("non_overlapping_populations", "POPULATION_OVERLAP_NOT_RESOLVED"),
    ],
)
def test_missing_metadata(
    valid_data, valid_metadata, field, reason
):
    del valid_metadata[field]

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, reason)


@pytest.mark.parametrize(
    "column",
    [
        "period",
        "organism",
        "antibiotic",
        "location",
        "number_tested",
        "number_resistant",
        "number_intermediate",
        "number_susceptible",
        "breakpoint_standard",
        "specimen",
        "reporting_frequency",
        "population_scope",
    ],
)
def test_missing_required_column(
    valid_data, valid_metadata, column
):
    data = valid_data.drop(columns=[column])

    result = assess_dataset_guard(
        data, metadata=valid_metadata
    )

    assert_blocked(result, "MISSING_REQUIRED_COLUMNS")
    assert column in result["missing_columns"]


@pytest.mark.parametrize(
    "column,value",
    [
        ("patient_id", "SYNTHETIC-ID"),
        ("mic_value", 8),
        ("zone_diameter", 20),
        ("resistance_percentage", 30),
        ("hospital_id", "SYNTHETIC-HOSPITAL"),
    ],
)
def test_unrepresented_columns(
    valid_data, valid_metadata, column, value
):
    valid_data[column] = value

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "UNREPRESENTED_COLUMNS")
    assert column in result["unexpected_columns"]


@pytest.mark.parametrize(
    "column,value,reason",
    [
        ("specimen", "Urine", "INCONSISTENT_SPECIMEN"),
        (
            "reporting_frequency",
            "annual",
            "INCONSISTENT_REPORTING_FREQUENCY",
        ),
        (
            "population_scope",
            "Different population",
            "INCONSISTENT_POPULATION_SCOPE",
        ),
    ],
)
def test_inconsistent_context(
    valid_data, valid_metadata, column, value, reason
):
    valid_data.loc[1, column] = value

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, reason)


@pytest.mark.parametrize(
    "column",
    ["specimen", "reporting_frequency", "population_scope"],
)
def test_missing_context(
    valid_data, valid_metadata, column
):
    valid_data.loc[0, column] = ""

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(
        result, f"INVALID_{column.upper()}"
    )


@pytest.mark.parametrize(
    "frequency",
    ["annual", "semiannual", "quarterly", "unknown"],
)
def test_unsupported_frequency(
    valid_data, valid_metadata, frequency
):
    valid_data["reporting_frequency"] = frequency

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "MONTHLY_FREQUENCY_REQUIRED")


def test_invalid_month_start(valid_data, valid_metadata):
    valid_data.loc[0, "period"] = "2023-01-15"

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "INVALID_MONTH_START")


def test_mixed_ast_standards(valid_data, valid_metadata):
    valid_data.loc[1, "breakpoint_standard"] = "EUCAST"

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "MIXED_AST_STANDARDS")


@pytest.mark.parametrize(
    "standard",
    ["Unknown", "Other"],
)
def test_unapproved_ast_standard(
    valid_data, valid_metadata, standard
):
    valid_data["breakpoint_standard"] = standard

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "AST_STANDARD_REVIEW_REQUIRED")


def test_eucast_dataset(valid_data, valid_metadata):
    valid_data["breakpoint_standard"] = "EUCAST"

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert result["synthetic_payload_candidate"] is True


def test_invalid_counts(valid_data, valid_metadata):
    valid_data.loc[0, "number_resistant"] = 500

    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert_blocked(result, "RECORD_COMPATIBILITY_FAILED")


def test_duplicate_records(valid_data, valid_metadata):
    data = pd.concat(
        [valid_data, valid_data.iloc[[0]]],
        ignore_index=True,
    )

    result = assess_dataset_guard(
        data, metadata=valid_metadata
    )

    assert_blocked(result, "RECORD_COMPATIBILITY_FAILED")


def test_empty_dataset(valid_data, valid_metadata):
    result = assess_dataset_guard(
        valid_data.iloc[0:0],
        metadata=valid_metadata,
    )

    assert_blocked(result, "EMPTY_DATASET")


def test_invalid_dataframe(valid_metadata):
    with pytest.raises(TypeError):
        assess_dataset_guard(
            None, metadata=valid_metadata
        )


def test_invalid_metadata_type(valid_data):
    with pytest.raises(TypeError):
        assess_dataset_guard(
            valid_data, metadata=None
        )


def test_duplicate_columns(valid_data, valid_metadata):
    data = pd.concat(
        [valid_data, valid_data[["specimen"]]],
        axis=1,
    )

    with pytest.raises(ValueError):
        assess_dataset_guard(
            data, metadata=valid_metadata
        )


def test_original_data_preserved(valid_data, valid_metadata):
    original = valid_data.copy(deep=True)
    original_metadata = valid_metadata.copy()

    assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    pd.testing.assert_frame_equal(valid_data, original)
    assert valid_metadata == original_metadata


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_approval_safeguards(
    valid_data, valid_metadata, field
):
    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert result[field] is False


def test_scientific_validation_not_assumed(
    valid_data, valid_metadata
):
    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert result["scientific_validation_status"] == "NOT_ESTABLISHED"
    assert result["authorization_status"] == "NOT_EVALUATED"


def test_context_preserved(valid_data, valid_metadata):
    result = assess_dataset_guard(
        valid_data, metadata=valid_metadata
    )

    assert result["dataset_context"] == {
        "specimen": "blood",
        "reporting_frequency": "monthly",
        "population_scope": "synthetic surveillance population",
    }