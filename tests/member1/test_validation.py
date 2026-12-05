"""Automated tests for non-destructive AMR data validation."""

import pandas as pd
import pytest

from data_engineering.validation import validate_dataset


def make_valid_data():

    return pd.DataFrame({
        "record_id": ["001", "002", "003"],
        "organism": [
            "E. coli",
            "K. pneumoniae",
            "E. coli"
        ],
        "antibiotic": [
            "Amikacin",
            "Meropenem",
            "Ciprofloxacin"
        ],
        "ast_result": ["S", "R", "I"]
    })


def assert_issue(data, code):

    result = validate_dataset(data)

    assert code in result["issue_counts"]
    assert result["analytics_approved"] is False
    assert result["production_approved"] is False

    return result


def test_valid_dataset():

    result = validate_dataset(make_valid_data())

    assert result["issue_count"] == 0
    assert result["validation_status"] == (
        "STRUCTURAL_SCREEN_PASSED"
    )


def test_empty_dataset():

    result = validate_dataset(
        pd.DataFrame(columns=["organism", "antibiotic"])
    )

    assert "EMPTY_DATASET" in result["issue_counts"]
    assert result["validation_status"] == (
        "STRUCTURAL_VALIDATION_FAILED"
    )


def test_invalid_input_type():

    with pytest.raises(TypeError):
        validate_dataset(["sample"])


def test_missing_required_column():

    result = validate_dataset(
        make_valid_data(),
        required_columns=["collection_date"]
    )

    assert result["missing_required_columns"] == [
        "collection_date"
    ]

    assert result["error_count"] == 1


def test_case_insensitive_required_column():

    result = validate_dataset(
        make_valid_data(),
        required_columns=["ORGANISM"]
    )

    assert result["missing_required_columns"] == []


@pytest.mark.parametrize(
    "value",
    ["", " ", None, float("nan"), pd.NA]
)
def test_missing_identifier(value):

    data = pd.DataFrame({
        "organism": [value],
        "antibiotic": ["Amikacin"]
    })

    assert_issue(data, "MISSING_REQUIRED_VALUE")


def test_entire_column_missing():

    data = pd.DataFrame({
        "organism": ["E. coli", "K. pneumoniae"],
        "notes": [None, None]
    })

    assert_issue(data, "ENTIRE_COLUMN_MISSING")


@pytest.mark.parametrize(
    "value",
    ["S", "I", "R", "s", "i", "r", " R "]
)
def test_valid_ast_categories(value):

    data = pd.DataFrame({
        "ast_result": [value]
    })

    result = validate_dataset(data)

    assert "INVALID_AST_CATEGORY" not in (
        result["issue_counts"]
    )


@pytest.mark.parametrize(
    "value",
    ["INVALID", "X", "A", "SR", "123"]
)
def test_invalid_ast_categories(value):

    data = pd.DataFrame({
        "ast_result": [value]
    })

    assert_issue(data, "INVALID_AST_CATEGORY")


@pytest.mark.parametrize(
    "value",
    [-1, 2.5, "abc", float("inf"), True]
)
def test_invalid_counts(value):

    data = pd.DataFrame({
        "number_tested": [value]
    })

    assert_issue(data, "INVALID_COUNT")


@pytest.mark.parametrize(
    "value",
    [0, 1, 100, "25"]
)
def test_valid_counts(value):

    data = pd.DataFrame({
        "number_tested": [value]
    })

    result = validate_dataset(data)

    assert "INVALID_COUNT" not in result["issue_counts"]


@pytest.mark.parametrize(
    "value",
    [-1, 101, "abc", float("inf"), True]
)
def test_invalid_percentages(value):

    data = pd.DataFrame({
        "resistance_percentage": [value]
    })

    assert_issue(data, "INVALID_PERCENTAGE")


@pytest.mark.parametrize(
    "value",
    [0, 100, 42.5, "50"]
)
def test_valid_percentages(value):

    data = pd.DataFrame({
        "resistance_percentage": [value]
    })

    result = validate_dataset(data)

    assert "INVALID_PERCENTAGE" not in (
        result["issue_counts"]
    )


@pytest.mark.parametrize(
    "value",
    [-1, "abc", "<=2", ">16", float("inf")]
)
def test_measurement_review(value):

    data = pd.DataFrame({
        "mic_value": [value]
    })

    assert_issue(data, "MEASUREMENT_REQUIRES_REVIEW")


def test_exact_duplicate_detection():

    data = make_valid_data()

    data = pd.concat(
        [data, data.iloc[[0]]],
        ignore_index=True
    )

    result = validate_dataset(data)

    assert result["duplicate_group_records"] == 2
    assert result["potential_redundant_records"] == 1
    assert result["records_removed"] == 0


def test_repeated_record_identifier():

    data = pd.DataFrame({
        "record_id": ["001", "001"],
        "organism": ["E. coli", "K. pneumoniae"]
    })

    result = assert_issue(
        data,
        "REPEATED_RECORD_ID"
    )

    assert result["issue_counts"]["REPEATED_RECORD_ID"] == 2


def test_distinct_leading_zero_identifiers():

    data = pd.DataFrame({
        "record_id": ["001", "1"]
    })

    result = validate_dataset(data)

    assert "REPEATED_RECORD_ID" not in (
        result["issue_counts"]
    )


def test_resistant_exceeds_tested():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [110]
    })

    assert_issue(data, "RESISTANT_EXCEEDS_TESTED")


def test_susceptible_exceeds_tested():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_susceptible": [120]
    })

    assert_issue(data, "SUSCEPTIBLE_EXCEEDS_TESTED")


def test_intermediate_exceeds_tested():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_intermediate": [110]
    })

    assert_issue(data, "INTERMEDIATE_EXCEEDS_TESTED")


def test_combined_ast_counts():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [40],
        "number_susceptible": [60],
        "number_intermediate": [10]
    })

    assert_issue(data, "AST_COUNTS_EXCEED_TESTED")


def test_valid_combined_ast_counts():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [40],
        "number_susceptible": [50],
        "number_intermediate": [10]
    })

    result = validate_dataset(data)

    assert result["issue_count"] == 0


def test_percentage_mismatch():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [40],
        "resistance_percentage": [80]
    })

    assert_issue(
        data,
        "RESISTANCE_PERCENTAGE_MISMATCH"
    )


def test_correct_percentage():

    data = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [40],
        "resistance_percentage": [40]
    })

    result = validate_dataset(data)

    assert result["issue_count"] == 0


def test_rounded_percentage():

    data = pd.DataFrame({
        "number_tested": [3],
        "number_resistant": [1],
        "resistance_percentage": [33]
    })

    result = validate_dataset(data)

    assert result["issue_count"] == 0


def test_zero_denominator():

    data = pd.DataFrame({
        "number_tested": [0],
        "number_resistant": [0],
        "resistance_percentage": [20]
    })

    assert_issue(
        data,
        "PERCENTAGE_WITH_ZERO_DENOMINATOR"
    )


def test_reported_percentage_without_count():

    data = pd.DataFrame({
        "number_tested": [100],
        "reported_resistance_percentage": [42.5]
    })

    result = validate_dataset(data)

    assert result["issue_count"] == 0
    assert "number_resistant" not in data.columns
    assert result["analytics_approved"] is False


@pytest.mark.parametrize(
    "first,second",
    [
        ("organism", "Bacteria"),
        ("number_tested", "Total_Tested"),
        ("number_resistant", "Resistant"),
        ("mic_value", "MIC"),
        ("ast_result", "ast_category")
    ]
)
def test_conflicting_aliases(first, second):

    data = pd.DataFrame({
        first: [1],
        second: [2]
    })

    result = assert_issue(
        data,
        "CONFLICTING_COLUMN_ALIASES"
    )

    assert result["validation_status"] == (
        "STRUCTURAL_VALIDATION_FAILED"
    )


def test_duplicate_column_names():

    data = pd.DataFrame(
        [["A", "B"]],
        columns=["organism", "Organism"]
    )

    with pytest.raises(ValueError, match="Duplicate"):
        validate_dataset(data)


def test_empty_column_name():

    data = pd.DataFrame(
        [["A", "B"]],
        columns=["organism", ""]
    )

    with pytest.raises(ValueError, match="Empty column"):
        validate_dataset(data)


def test_nontext_column_name():

    data = pd.DataFrame({
        123: ["A"]
    })

    with pytest.raises(ValueError, match="must be text"):
        validate_dataset(data)


def test_source_row_traceability():

    data = pd.DataFrame({
        "ast_result": ["S", "INVALID"]
    })

    metadata = {
        "source_sha256": "a" * 64,
        "source_row_references": [
            {"source_start_line": 2},
            {"source_start_line": 5}
        ]
    }

    result = validate_dataset(data, metadata)

    issue = next(
        item
        for item in result["issues"]
        if item["issue_code"] == "INVALID_AST_CATEGORY"
    )

    assert issue["source_reference"] == {
        "source_start_line": 5
    }

    assert result["source_sha256"] == "a" * 64


def test_reference_count_mismatch():

    data = make_valid_data()

    metadata = {
        "source_row_references": [
            {"source_start_line": 2}
        ]
    }

    with pytest.raises(ValueError, match="reference count"):
        validate_dataset(data, metadata)


def test_column_quality_profile():

    data = pd.DataFrame({
        "organism": ["E. coli", "", "E. coli", None]
    })

    result = validate_dataset(data)

    profile = result["column_profiles"][0]

    assert profile["missing_count"] == 2
    assert profile["nonmissing_count"] == 2
    assert profile["missing_percentage"] == 50
    assert profile["distinct_nonmissing_values"] == 1


def test_original_data_unchanged():

    data = pd.DataFrame({
        "organism": ["E. coli", ""],
        "ast_result": ["S", "INVALID"]
    })

    original = data.copy(deep=True)

    result = validate_dataset(data)

    pd.testing.assert_frame_equal(
        original,
        data
    )

    assert result["records_removed"] == 0
    assert result["values_modified"] == 0


def test_approval_safeguards():

    result = validate_dataset(make_valid_data())

    assert result["analytics_approved"] is False
    assert result["production_approved"] is False

    assert result["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )

    assert result["authorization_status"] == (
        "NOT_EVALUATED"
    )


@pytest.mark.parametrize(
    "values",
    [
        {
            "number_tested": 10,
            "Total_Tested": 100,
            "number_resistant": 50
        },
        {
            "number_tested": 100,
            "number_resistant": 150,
            "Resistant": 40
        },
        {
            "number_tested": 10,
            "Total_Tested": 100,
            "number_resistant": 150,
            "Resistant": 5
        }
    ]
)
def test_ambiguous_counts_not_compared(values):

    data = pd.DataFrame([values])

    result = validate_dataset(data)

    assert "CONFLICTING_COLUMN_ALIASES" in (
        result["issue_counts"]
    )

    assert "RESISTANT_EXCEEDS_TESTED" not in (
        result["issue_counts"]
    )

    assert result["validation_status"] == (
        "STRUCTURAL_VALIDATION_FAILED"
    )

    assert result["analytics_approved"] is False


def test_unambiguous_alias_counts_compared():

    data = pd.DataFrame({
        "Total_Tested": [100],
        "Resistant": [120]
    })

    result = validate_dataset(data)

    assert "RESISTANT_EXCEEDS_TESTED" in (
        result["issue_counts"]
    )


def test_ambiguous_counts_percentage_not_compared():

    data = pd.DataFrame({
        "number_tested": [100],
        "Total_Tested": [200],
        "number_resistant": [40],
        "resistance_percentage": [80]
    })

    result = validate_dataset(data)

    assert "CONFLICTING_COLUMN_ALIASES" in (
        result["issue_counts"]
    )

    assert "RESISTANCE_PERCENTAGE_MISMATCH" not in (
        result["issue_counts"]
    )
