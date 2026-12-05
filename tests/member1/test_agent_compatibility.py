"""Automated tests for agent structural compatibility."""

from datetime import date

import pandas as pd
import pytest

from data_engineering.agent_compatibility import (
    normalize_integer,
    normalize_reporting_year,
    normalize_period,
    normalize_ast_standard,
    validate_candidate_record,
    assess_agent_compatibility,
)


@pytest.fixture
def valid_record():
    return {
        "period": "2023-01-01",
        "organism": "Escherichia coli",
        "antibiotic": "Amikacin",
        "location": "Synthetic Demo Region",
        "number_tested": 100,
        "number_resistant": 30,
        "number_intermediate": 10,
        "number_susceptible": 60,
        "breakpoint_standard": "CLSI",
    }


@pytest.mark.parametrize(
    "value,expected",
    [
        (100, 100),
        ("100", 100),
        (100.0, 100),
        ("100.0", 100),
        (" 25 ", 25),
        (0, 0),
        ("0", 0),
    ],
)
def test_valid_integer(value, expected):
    assert normalize_integer(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        -1,
        "-10",
        2.5,
        "2.5",
        None,
        "",
        "unknown",
        "abc",
        True,
        False,
        float("inf"),
        float("nan"),
    ],
)
def test_invalid_integer(value):
    with pytest.raises(ValueError):
        normalize_integer(value)


def test_positive_minimum():
    with pytest.raises(ValueError):
        normalize_integer(0, minimum=1)


@pytest.mark.parametrize(
    "value",
    [2023, "2023", 2023.0, "2023.0"],
)
def test_reporting_year(value):
    assert normalize_reporting_year(value) == 2023


@pytest.mark.parametrize(
    "value",
    [1899, 2999, 2023.5, None, "invalid"],
)
def test_invalid_reporting_year(value):
    with pytest.raises(ValueError):
        normalize_reporting_year(value)


def test_valid_period():
    assert normalize_period("2023-01-01") == date(2023, 1, 1)


@pytest.mark.parametrize(
    "value",
    [
        "2023",
        "2023-01",
        "2023-02-30",
        "2999-01-01",
        None,
        2023,
        "01/01/2023",
    ],
)
def test_invalid_period(value):
    with pytest.raises(ValueError):
        normalize_period(value)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("CLSI", "CLSI"),
        ("clsi", "CLSI"),
        (" EUCAST ", "EUCAST"),
        ("other", "Other"),
        ("unknown", "Unknown"),
        (None, "Unknown"),
    ],
)
def test_ast_standard(value, expected):
    assert normalize_ast_standard(value) == expected


def test_unsupported_ast_standard():
    with pytest.raises(ValueError):
        normalize_ast_standard("INVALID_STANDARD")


def test_valid_candidate(valid_record):
    record = validate_candidate_record(valid_record)

    assert record.tested_count == 100
    assert record.resistant_count == 30
    assert record.intermediate_count == 10
    assert record.susceptible_count == 60
    assert record.bacteria == "Escherichia coli"


def test_string_counts(valid_record):
    valid_record["number_tested"] = "100"
    valid_record["number_resistant"] = "30"
    valid_record["number_intermediate"] = "10"
    valid_record["number_susceptible"] = "60"

    record = validate_candidate_record(valid_record)

    assert type(record.tested_count) is int
    assert record.tested_count == 100


@pytest.mark.parametrize(
    "field",
    [
        "period",
        "organism",
        "antibiotic",
        "location",
        "number_tested",
        "number_resistant",
        "number_intermediate",
        "number_susceptible",
    ],
)
def test_missing_required_field(valid_record, field):
    del valid_record[field]

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_count_mismatch(valid_record):
    valid_record["number_susceptible"] = 50

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_zero_tested_count(valid_record):
    valid_record["number_tested"] = 0

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_percentage_not_converted_to_counts(valid_record):
    del valid_record["number_resistant"]
    valid_record["resistance_percentage"] = 30.0

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_year_not_converted_to_date(valid_record):
    del valid_record["period"]
    valid_record["reporting_year"] = 2023

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_country_not_assumed_as_location(valid_record):
    del valid_record["location"]
    valid_record["country"] = "India"

    with pytest.raises(ValueError):
        validate_candidate_record(valid_record)


def test_valid_dataframe(valid_record):
    data = pd.DataFrame([valid_record])

    result = assess_agent_compatibility(data)

    assert result["compatibility_status"] == "STRUCTURAL_CONTRACT_MATCH"
    assert result["compatible_records"] == 1
    assert result["incompatible_records"] == 0


def test_invalid_dataframe(valid_record):
    valid_record["number_resistant"] = -5

    result = assess_agent_compatibility(
        pd.DataFrame([valid_record])
    )

    assert result["compatibility_status"] == "INCOMPATIBLE"
    assert result["incompatible_records"] == 1


def test_partial_compatibility(valid_record):
    invalid = valid_record.copy()
    invalid["number_resistant"] = -5

    result = assess_agent_compatibility(
        pd.DataFrame([valid_record, invalid])
    )

    assert result["compatibility_status"] == "PARTIALLY_COMPATIBLE"
    assert result["compatible_records"] == 1
    assert result["incompatible_records"] == 1


def test_duplicate_records(valid_record):
    result = assess_agent_compatibility(
        pd.DataFrame([valid_record, valid_record.copy()])
    )

    assert result["duplicate_records"] == 1
    assert result["compatible_records"] == 1
    assert result["incompatible_records"] == 1


def test_case_insensitive_duplicates(valid_record):
    duplicate = valid_record.copy()
    duplicate["organism"] = "escherichia coli"

    result = assess_agent_compatibility(
        pd.DataFrame([valid_record, duplicate])
    )

    assert result["duplicate_records"] == 1


def test_empty_dataset():
    result = assess_agent_compatibility(pd.DataFrame())

    assert result["compatibility_status"] == "EMPTY_DATASET"
    assert result["total_records"] == 0


def test_invalid_input():
    with pytest.raises(TypeError):
        assess_agent_compatibility(None)


def test_duplicate_columns():
    data = pd.DataFrame(
        [[1, 2]],
        columns=["number_tested", "number_tested"],
    )

    with pytest.raises(ValueError):
        assess_agent_compatibility(data)


def test_original_data_preserved(valid_record):
    data = pd.DataFrame([valid_record])
    original = data.copy(deep=True)

    assess_agent_compatibility(data)

    pd.testing.assert_frame_equal(data, original)


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_approval_safeguards(valid_record, field):
    result = assess_agent_compatibility(
        pd.DataFrame([valid_record])
    )

    assert result[field] is False


def test_scientific_validation_not_assumed(valid_record):
    result = assess_agent_compatibility(
        pd.DataFrame([valid_record])
    )

    assert result["scientific_validation_status"] == "NOT_ESTABLISHED"
    assert result["authorization_status"] == "NOT_EVALUATED"