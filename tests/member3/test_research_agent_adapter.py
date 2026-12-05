import json

import pytest

from ml_risk.research_agent_adapter import (
    get_research_tool_definitions,
    execute_research_tool,
    validate_evaluation_report,
    build_research_evidence_summary,
)


@pytest.fixture
def report():

    return {
        "synthetic": False,
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "production_approved": False,
        "source_authorization_verified": False,
        "scientific_validation_completed": False,
        "dataset_count": 1,
        "research_inventory_records": 100,
        "forecast_holdout_year": 2024,
        "forecast_holdout_observations": 4,
        "new_independent_holdout_observations": 0,
        "selected_model_metrics": {
            "observations": 4,
            "mae_pp": 2.5,
            "rmse_pp": 3.0,
            "mape_percent": 12.0,
            "wape_percent": 5.0,
            "median_absolute_error_pp": 2.0,
            "maximum_error_pp": 8.0,
            "within_5_pp_percent": 75.0,
            "within_5_pp_count": 3,
            "within_10_pp_percent": 100.0,
            "within_10_pp_count": 4,
        },
        "model_comparison": {
            "Persistence": {"mae_pp": 2.0},
        },
        "resistance_band_analysis": [],
        "model_selection_distribution": {},
        "risk_classification_accuracy": None,
        "anomaly_detection_accuracy": None,
        "early_warning_accuracy": None,
        "live_agent_accuracy": None,
        "limitations": [
            "Software test fixture only."
        ],
    }


@pytest.fixture
def report_path(tmp_path, report):

    path = tmp_path / "research_report.json"

    path.write_text(
        json.dumps(report),
        encoding="utf-8",
    )

    return path


def test_tool_definitions():

    definitions = get_research_tool_definitions()

    assert len(definitions) == 4

    names = {
        item["function"]["name"]
        for item in definitions
    }

    assert len(names) == 4

    for item in definitions:

        assert item["function"]["parameters"][
            "additionalProperties"
        ] is False


def test_valid_report(report):

    assert validate_evaluation_report(report) == report


@pytest.mark.parametrize(
    "name",
    [
        "get_research_evaluation_summary",
        "get_research_model_comparison",
        "get_research_error_analysis",
        "get_research_limitations",
    ],
)
def test_research_tools(name, report_path):

    result = execute_research_tool(
        name,
        {},
        report_path=report_path,
    )

    assert result["success"] is True
    assert result["research_only"] is True
    assert result["overall_accuracy"] is None
    assert result["clinical_use"] is False
    assert result["production_approved"] is False
    assert result["live_agent_registered"] is False

    json.dumps(result, allow_nan=False)


def test_unknown_tool(report_path):

    result = execute_research_tool(
        "unknown",
        {},
        report_path=report_path,
    )

    assert result["success"] is False


def test_invalid_tool_type(report_path):

    result = execute_research_tool(
        [],
        {},
        report_path=report_path,
    )

    assert result["success"] is False


def test_untrusted_arguments(report_path):

    result = execute_research_tool(
        "get_research_evaluation_summary",
        {"report_path": "secret.json"},
        report_path=report_path,
    )

    assert result["success"] is False


def test_missing_report(tmp_path):

    result = execute_research_tool(
        "get_research_evaluation_summary",
        {},
        report_path=tmp_path / "missing.json",
    )

    assert result["success"] is False


def test_invalid_json(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_text(
        "invalid json",
        encoding="utf-8",
    )

    result = execute_research_tool(
        "get_research_evaluation_summary",
        {},
        report_path=path,
    )

    assert result["success"] is False


@pytest.mark.parametrize(
    "key",
    [
        "synthetic",
        "production_approved",
        "source_authorization_verified",
        "scientific_validation_completed",
    ],
)
def test_unsupported_status(report, key):

    report[key] = True

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


@pytest.mark.parametrize(
    "key",
    [
        "risk_classification_accuracy",
        "anomaly_detection_accuracy",
        "early_warning_accuracy",
        "live_agent_accuracy",
    ],
)
def test_unsupported_accuracy(report, key):

    report[key] = 99.0

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


def test_invalid_tolerance_percentage(report):

    report["selected_model_metrics"][
        "within_5_pp_percent"
    ] = 99.0

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


def test_invalid_observation_count(report):

    report["forecast_holdout_observations"] = 100

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


def test_non_finite_metric(report):

    report["selected_model_metrics"][
        "mae_pp"
    ] = float("nan")

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


def test_invalid_rmse(report):

    report["selected_model_metrics"][
        "rmse_pp"
    ] = 1.0

    with pytest.raises(ValueError):

        validate_evaluation_report(report)


def test_summary(report_path):

    summary = build_research_evidence_summary(
        report_path=report_path,
    )

    assert "75.00%" in summary
    assert "100.00%" in summary
    assert "not overall platform accuracy" in summary
    assert "not intended for clinical decisions" in summary
    assert "remain pending" in summary
