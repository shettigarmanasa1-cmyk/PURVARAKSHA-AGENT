"""Automated tests for AMR analytical suitability screening."""

import pandas as pd
import pytest

from data_engineering.suitability_engine import (
    ANALYSIS_TYPES,
    BACKEND_ANALYSES,
    has_columns,
    populated_column,
    measurement_present,
    make_assessment,
    assess_suitability,
)


BASE = {
    "organism": "Escherichia coli",
    "antibiotic": "Amikacin",
}

MONTHLY = (
    "monthly_trends",
    "forecasting",
    "anomaly_detection",
    "early_warning",
    "alert_explanation",
)


def aggregate(**extra):

    return pd.DataFrame([{
        **BASE,
        "number_tested": 100,
        "number_resistant": 40,
        "resistance_percentage": 40,
        "reporting_year": 2024,
        "reporting_frequency": "annual",
        **extra,
    }])


def assessments(data):

    result = assess_suitability(data)

    return {
        item["analysis_type"]: item
        for item in result["assessments"]
    }


@pytest.mark.parametrize(
    "rows,columns,expected",
    [
        ([{"a": 1, "b": 2}], ("a", "b"), True),
        ([{"a": 0, "b": 0}], ("a", "b"), True),
        ([{"a": 1, "b": ""}], ("a", "b"), False),
        ([{"a": 1}], ("a", "b"), False),
        ([{"a": None}], ("a",), False),
        ([{"a": "unknown"}], ("a",), False),
        ([{"a": " "}], ("a",), False),
        ([], ("a",), False),
        ([{"a": 1}], (), False),
        (
            [{"a": 1, "b": ""}, {"a": "", "b": 2}],
            ("a", "b"),
            False,
        ),
        (
            [{"a": 1, "b": ""}, {"a": 2, "b": 3}],
            ("a", "b"),
            True,
        ),
    ]
)
def test_required_values(rows, columns, expected):

    assert has_columns(
        pd.DataFrame(rows),
        columns
    ) is expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, True),
        (10, True),
        ("R", True),
        ("", False),
        (None, False),
        ("unknown", False),
        (" ", False),
    ]
)
def test_populated_column(value, expected):

    data = pd.DataFrame([{"value": value}])

    assert populated_column(
        data, "value"
    ) is expected


def test_missing_column():

    assert populated_column(
        pd.DataFrame({"a": [1]}),
        "b"
    ) is False


@pytest.mark.parametrize(
    "kind,value,unit,target,expected",
    [
        ("MIC", 4, "mg/L", "MIC", True),
        ("mic", 4, "mg/L", "MIC", True),
        ("ZONE_DIAMETER", 20, "mm", "ZONE_DIAMETER", True),
        ("ZONE_DIAMETER", 20, "mm", "MIC", False),
        ("MIC", "", "mg/L", "MIC", False),
        ("MIC", 4, "", "MIC", False),
        ("MIC", None, None, "MIC", False),
    ]
)
def test_measurement_presence(
    kind, value, unit, target, expected
):

    data = pd.DataFrame([{
        "measurement_type": kind,
        "measurement_value": value,
        "measurement_unit": unit,
    }])

    assert measurement_present(
        data, target
    ) is expected


def test_measurements_not_combined_across_rows():

    data = pd.DataFrame([
        {
            "measurement_type": "MIC",
            "measurement_value": 4,
            "measurement_unit": "",
        },
        {
            "measurement_type": "MIC",
            "measurement_value": "",
            "measurement_unit": "mg/L",
        },
    ])

    assert measurement_present(data, "MIC") is False


def test_measurement_type_separation():

    data = pd.DataFrame([
        {
            "measurement_type": "MIC",
            "measurement_value": "",
            "measurement_unit": "",
        },
        {
            "measurement_type": "ZONE_DIAMETER",
            "measurement_value": 20,
            "measurement_unit": "mm",
        },
    ])

    assert measurement_present(data, "MIC") is False

    assert measurement_present(
        data, "ZONE_DIAMETER"
    ) is True


def test_valid_aggregate_candidate():

    result = assess_suitability(aggregate())

    assert result["dataset_type"] == (
        "aggregated_count_based"
    )

    assert "aggregated_resistance" in (
        result["structural_candidates"]
    )

    assert result["approved_analyses"] == []


@pytest.mark.parametrize(
    "extra",
    [
        {"number_resistant": 150},
        {"number_tested": -10},
        {"number_resistant": -1},
        {"number_tested": "invalid"},
        {"number_resistant": 2.5},
        {"resistance_percentage": 150},
        {"resistance_percentage": -5},
        {"resistance_percentage": 90},
    ]
)
def test_invalid_aggregate_not_candidate(extra):

    result = assess_suitability(
        aggregate(**extra)
    )

    assert result["structural_candidates"] == []
    assert result["approved_analyses"] == []
    assert result["analytics_approved"] is False


@pytest.mark.parametrize(
    "analysis_type",
    MONTHLY
)
def test_annual_data_blocks_monthly(analysis_type):

    result = assessments(aggregate())

    assert result[analysis_type]["status"] == (
        "UNSUPPORTED"
    )


@pytest.mark.parametrize(
    "analysis_type",
    ["resistance", "antibiogram", "mic"]
)
def test_aggregate_blocks_isolate_analysis(analysis_type):

    result = assessments(aggregate())

    assert result[analysis_type]["status"] == (
        "UNSUPPORTED"
    )


def test_percentage_only_dataset():

    data = pd.DataFrame([{
        **BASE,
        "reported_resistance_percentage": 40,
        "reporting_year": 2024,
        "reporting_frequency": "annual",
    }])

    result = assessments(data)

    assert result["aggregated_resistance"]["status"] == (
        "UNSUPPORTED"
    )

    assert result[
        "reported_resistance_summary"
    ]["status"] == "REVIEW_REQUIRED"


def test_susceptibility_not_resistance():

    data = pd.DataFrame([{
        **BASE,
        "number_tested": 100,
        "number_susceptible": 60,
        "susceptibility_percentage": 60,
        "reported_ast_category": "S",
        "reporting_frequency": "annual",
        "reporting_year": 2024,
    }])

    result = assessments(data)

    assert result["aggregated_resistance"]["status"] == (
        "UNSUPPORTED"
    )

    assert result["susceptibility_summary"]["status"] == (
        "REVIEW_REQUIRED"
    )


def test_antibiotic_group_not_individual_drug():

    data = aggregate(
        antibiotic_level="ANTIBIOTIC_GROUP"
    )

    result = assess_suitability(data)

    assert result["dataset_type"] == (
        "aggregated_antibiotic_group"
    )

    assert "aggregated_resistance" not in (
        result["structural_candidates"]
    )


def test_reported_target_not_individual_drug():

    data = aggregate(
        antibiotic_level="REPORTED_TARGET"
    )

    result = assess_suitability(data)

    assert result["dataset_type"] == (
        "aggregated_reported_target"
    )

    assert "aggregated_resistance" not in (
        result["structural_candidates"]
    )


def test_isolate_requires_review():

    data = pd.DataFrame([{
        **BASE,
        "ast_result": "R",
    }])

    result = assessments(data)

    assert result["antibiogram"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["resistance"]["status"] == (
        "REVIEW_REQUIRED"
    )


def test_genome_linked_ast_not_clinical_antibiogram():

    data = pd.DataFrame([{
        **BASE,
        "genome_id": "SYNTHETIC_GENOME",
        "ast_result": "R",
    }])

    result = assessments(data)

    assert result["genome_linked_ast_summary"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["antibiogram"]["status"] == (
        "UNSUPPORTED"
    )


def test_genome_linked_mic():

    data = pd.DataFrame([{
        **BASE,
        "genome_id": "SYNTHETIC_GENOME",
        "measurement_type": "MIC",
        "measurement_value": 4,
        "measurement_unit": "mg/L",
    }])

    result = assessments(data)

    assert result["genome_linked_mic_summary"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["mic"]["status"] == "UNSUPPORTED"


def test_zone_not_mic():

    data = pd.DataFrame([{
        **BASE,
        "genome_id": "SYNTHETIC_GENOME",
        "measurement_type": "ZONE_DIAMETER",
        "measurement_value": 20,
        "measurement_unit": "mm",
    }])

    result = assessments(data)

    assert result["zone_analysis"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["genome_linked_mic_summary"]["status"] == (
        "INSUFFICIENT_DATA"
    )


def test_mixed_dataset():

    data = aggregate(ast_result="R")

    result = assess_suitability(data)

    assert result["dataset_type"] == "mixed"
    assert result["structural_candidates"] == []


def test_unknown_dataset():

    data = pd.DataFrame({"unrecognized": [1]})

    result = assess_suitability(data)

    assert result["dataset_type"] == "unknown"
    assert result["structural_candidates"] == []


def test_empty_dataset():

    result = assess_suitability(pd.DataFrame())

    assert result["record_count"] == 0
    assert result["structural_candidates"] == []
    assert result["approved_analyses"] == []


def test_invalid_input():

    with pytest.raises(TypeError):

        assess_suitability([{"organism": "E. coli"}])


def make_monthly(count):

    return pd.DataFrame([
        {
            **BASE,
            "source_id": "SYNTHETIC_SOURCE",
            "laboratory_id": "SYNTHETIC_LAB",
            "country": "India",
            "specimen_type": "Blood",
            "number_tested": 100,
            "number_resistant": 40,
            "resistance_percentage": 40,
            "reporting_frequency": "monthly",
            "reporting_period": str(month),
        }
        for month in pd.period_range(
            "2024-01",
            periods=count,
            freq="M"
        )
    ])


@pytest.mark.parametrize(
    "count,forecast_status,anomaly_status",
    [
        (1, "INSUFFICIENT_DATA", "INSUFFICIENT_DATA"),
        (4, "INSUFFICIENT_DATA", "INSUFFICIENT_DATA"),
        (5, "INSUFFICIENT_DATA", "REVIEW_REQUIRED"),
        (6, "REVIEW_REQUIRED", "REVIEW_REQUIRED"),
        (7, "REVIEW_REQUIRED", "REVIEW_REQUIRED"),
    ]
)
def test_monthly_requirements(
    count, forecast_status, anomaly_status
):

    result = assessments(make_monthly(count))

    assert result["forecasting"]["status"] == (
        forecast_status
    )

    assert result["anomaly_detection"]["status"] == (
        anomaly_status
    )


def test_monthly_gap():

    data = make_monthly(7)

    data = data.drop(index=2)

    result = assessments(data)

    assert result["forecasting"]["status"] == (
        "INSUFFICIENT_DATA"
    )

    assert result["monthly_trends"]["status"] == (
        "REVIEW_REQUIRED"
    )


def test_duplicate_month():

    data = make_monthly(6)

    data = pd.concat(
        [data, data.iloc[[0]]],
        ignore_index=True
    )

    result = assessments(data)

    assert result["forecasting"]["structural_candidate"] is False

    assert result["forecasting"]["execution_approved"] is False


def test_unknown_frequency_blocks_monthly():

    data = make_monthly(6)

    data["reporting_frequency"] = "unknown"

    result = assessments(data)

    assert result["forecasting"]["status"] == (
        "UNSUPPORTED"
    )


def test_annual_trend_requires_multiple_years():

    result = assessments(aggregate())

    assert result["annual_trends"]["status"] == (
        "INSUFFICIENT_DATA"
    )


def test_annual_trend_remains_under_review():

    data = pd.concat(
        [
            aggregate(reporting_year=2023),
            aggregate(reporting_year=2024),
        ],
        ignore_index=True
    )

    result = assessments(data)

    assert result["annual_trends"]["status"] == (
        "REVIEW_REQUIRED"
    )


def test_semiannual_summary():

    data = aggregate(
        reporting_frequency="semiannual",
        reporting_period_id="2024-H1",
    )

    result = assessments(data)

    assert result["semiannual_summary"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["forecasting"]["status"] == (
        "UNSUPPORTED"
    )


def test_mixed_reporting_periods():

    data = pd.concat(
        [
            aggregate(reporting_year=2023),
            aggregate(reporting_frequency="semiannual"),
        ],
        ignore_index=True
    )

    result = assessments(data)

    assert result["semiannual_summary"]["status"] == (
        "REVIEW_REQUIRED"
    )

    assert result["annual_trends"]["status"] == (
        "UNSUPPORTED"
    )


@pytest.mark.parametrize(
    "analysis_type",
    ANALYSIS_TYPES
)
def test_individual_assessment_safeguards(analysis_type):

    result = make_assessment(
        analysis_type,
        "STRUCTURAL_CANDIDATE"
    )

    assert result["available"] is False
    assert result["execution_approved"] is False

    assert result["backend_service_listed"] == (
        analysis_type in BACKEND_ANALYSES
    )

    assert result["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )

    assert result["authorization_status"] == (
        "NOT_EVALUATED"
    )


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "clinical_isolate_verified",
        "individual_patient_prediction_eligible",
        "backend_compatibility_verified",
    ]
)
def test_dataset_approval_safeguards(field):

    result = assess_suitability(make_monthly(6))

    assert result[field] is False


def test_patient_prediction_always_blocked():

    result = assessments(make_monthly(6))

    assert result[
        "individual_patient_prediction"
    ]["status"] == "UNSUPPORTED"


def test_all_analyses_returned():

    result = assess_suitability(aggregate())

    assert result["total_analyses"] == 17

    names = [
        item["analysis_type"]
        for item in result["assessments"]
    ]

    assert len(set(names)) == 17

    assert set(names) == set(ANALYSIS_TYPES)


def test_status_partition():

    result = assess_suitability(aggregate())

    combined = (
        result["structural_candidates"]
        + result["review_required_analyses"]
        + result["unsupported_analyses"]
        + result["insufficient_data_analyses"]
    )

    assert len(combined) == 17
    assert len(set(combined)) == 17


def test_no_models_executed():

    result = assess_suitability(make_monthly(6))

    assert result["models_executed"] == 0
    assert result["available_analyses"] == []
    assert result["approved_analyses"] == []


def test_original_data_preserved():

    data = make_monthly(6)

    original = data.copy(deep=True)

    result = assess_suitability(data)

    pd.testing.assert_frame_equal(original, data)

    assert result["records_removed"] == 0
    assert result["values_modified"] == 0
