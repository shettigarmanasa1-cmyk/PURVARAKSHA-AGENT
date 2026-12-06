"""Member 3 research analytics adapter.

Local, read-only research evidence operations.

This adapter is prepared for Member 2 integration.
It does not register tools in the live agent or
ingest unapproved research datasets.
"""

import json
import math
from pathlib import Path

from ml_risk.research_interface import (
    ALLOWED_TOOLS,
    research_response,
)


REPORT_PATH = Path(
    "data/local/reports/day8_final_evaluation.json"
)

MAX_RESPONSE_CHARACTERS = 80000

TOOL_DESCRIPTIONS = {
    "get_research_evaluation_summary": (
        "Retrieve exploratory historical AMR forecasting "
        "performance, evaluation scope and sample counts."
    ),
    "get_research_model_comparison": (
        "Compare historical forecasting model performance "
        "without claiming independent deployment validation."
    ),
    "get_research_error_analysis": (
        "Retrieve resistance-band error analysis and "
        "training-based model selection distribution."
    ),
    "get_research_limitations": (
        "Retrieve research limitations and unavailable "
        "predictive accuracy measurements."
    ),
}

MANDATORY_LIMITATIONS = (
    "Historical exploratory research evaluation only.",
    "Forecast tolerance agreement is not overall accuracy.",
    "No new independent validation observations were added.",
    "Scientific validation remains incomplete.",
    "Source authorization has not been independently verified.",
    "Not intended for patient diagnosis or treatment.",
)


def get_research_tool_definitions():
    """Return proposed tool definitions for team review."""

    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": TOOL_DESCRIPTIONS[name],
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
        }
        for name in ALLOWED_TOOLS
    ]


def _validate_number(value, label):

    if isinstance(value, bool):
        raise ValueError(f"Invalid number: {label}")

    if not isinstance(value, (int, float)):
        raise ValueError(f"Invalid number: {label}")

    if not math.isfinite(value):
        raise ValueError(f"Non-finite number: {label}")

    return float(value)


def validate_evaluation_report(report):
    """Validate the expected local Day 8 report."""

    if not isinstance(report, dict):
        raise ValueError("Research report must be an object.")

    expected = {
        "synthetic": False,
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "production_approved": False,
        "source_authorization_verified": False,
        "scientific_validation_completed": False,
    }

    for key, value in expected.items():
        observed = report.get(key)

        if isinstance(value, bool):
            valid = observed is value
        else:
            valid = observed == value

        if not valid:
            raise ValueError(
                f"Unexpected research status: {key}"
            )

    for key in (
        "dataset_count",
        "research_inventory_records",
        "forecast_holdout_observations",
        "new_independent_holdout_observations",
    ):
        value = report.get(key)

        if type(value) is not int or value < 0:
            raise ValueError(f"Invalid record count: {key}")

    observations = report["forecast_holdout_observations"]

    if observations <= 0:
        raise ValueError("No forecast observations.")

    if report["new_independent_holdout_observations"] != 0:
        raise ValueError("Unexpected independent validation claim.")

    if report["research_inventory_records"] < observations:
        raise ValueError("Inconsistent observation counts.")

    metrics = report["selected_model_metrics"]

    if metrics["observations"] != observations:
        raise ValueError("Forecast observation count mismatch.")

    for key in (
        "mae_pp",
        "rmse_pp",
        "maximum_error_pp",
        "median_absolute_error_pp",
    ):
        value = _validate_number(metrics[key], key)

        if not 0 <= value <= 100:
            raise ValueError(f"Invalid metric: {key}")

    if metrics["rmse_pp"] + 1e-9 < metrics["mae_pp"]:
        raise ValueError("RMSE cannot be smaller than MAE.")

    for tolerance in (5, 10):

        percent_key = f"within_{tolerance}_pp_percent"
        count_key = f"within_{tolerance}_pp_count"

        percentage = _validate_number(
            metrics[percent_key],
            percent_key,
        )

        count = metrics[count_key]

        if type(count) is not int:
            raise ValueError("Invalid tolerance count.")

        if not 0 <= count <= observations:
            raise ValueError("Tolerance count out of range.")

        expected_percentage = (
            count / observations * 100
        )

        if not math.isclose(
            percentage,
            expected_percentage,
            abs_tol=1e-6,
        ):
            raise ValueError(
                "Tolerance percentage does not match count."
            )

    if (
        metrics["within_5_pp_count"]
        > metrics["within_10_pp_count"]
    ):
        raise ValueError("Inconsistent tolerance counts.")

    for key in (
        "risk_classification_accuracy",
        "anomaly_detection_accuracy",
        "early_warning_accuracy",
        "live_agent_accuracy",
    ):
        if key not in report or report[key] is not None:
            raise ValueError(
                f"Unsupported predictive accuracy: {key}"
            )

    limitations = report.get("limitations")

    if not isinstance(limitations, list):
        raise ValueError("Research limitations missing.")

    if not limitations or not all(
        isinstance(item, str) and item.strip()
        for item in limitations
    ):
        raise ValueError("Invalid research limitations.")

    json.dumps(report, allow_nan=False)

    return report


def _error_response(tool_name, message):

    return {
        "success": False,
        "tool": tool_name,
        "error": message,
        "production_approved": False,
        "clinical_use": False,
    }


def execute_research_tool(
    tool_name,
    arguments=None,
    *,
    report_path=REPORT_PATH,
):
    """Execute a proposed local research evidence tool.

    report_path is a trusted developer configuration.
    It must never be supplied by a public agent request.
    """

    if not isinstance(tool_name, str):
        return _error_response(
            None,
            "Invalid research tool name.",
        )

    if tool_name not in ALLOWED_TOOLS:
        return _error_response(
            tool_name,
            "Unsupported research tool.",
        )

    if arguments is None:
        arguments = {}

    if not isinstance(arguments, dict) or arguments:
        return _error_response(
            tool_name,
            "This research tool accepts no arguments.",
        )

    try:
        path = Path(report_path)

        report = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        validate_evaluation_report(report)

        result = research_response(
            tool_name,
            report_path=path,
        )

        result.update({
            "research_only": True,
            "live_agent_registered": False,
            "independent_validation_completed": False,
            "overall_accuracy": None,
            "mandatory_limitations": list(
                MANDATORY_LIMITATIONS
            ),
        })

        serialized = json.dumps(
            result,
            allow_nan=False,
        )

        if len(serialized) > MAX_RESPONSE_CHARACTERS:
            return _error_response(
                tool_name,
                "Research response exceeds the allowed size.",
            )

        return result

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
    ):
        return _error_response(
            tool_name,
            "Research evidence is unavailable or invalid.",
        )


def build_research_evidence_summary(
    *,
    report_path=REPORT_PATH,
):
    """Build a deterministic evidence-based summary.

    This is not a live LLM-generated response.
    """

    result = execute_research_tool(
        "get_research_evaluation_summary",
        {},
        report_path=report_path,
    )

    if not result["success"]:
        return result["error"]

    data = result["data"]
    metrics = data["metrics"]

    return (
        f"The exploratory AMR research evaluation inspected "
        f"{data['research_inventory_records']} records across "
        f"{data['dataset_count']} datasets. "
        f"Forecasting was evaluated using "
        f"{data['forecast_holdout_observations']} historical "
        f"holdout observations from "
        f"{data['forecast_holdout_year']}. "
        f"The selected forecasting approach produced "
        f"MAE of {metrics['mae_pp']:.4f} percentage points "
        f"and RMSE of {metrics['rmse_pp']:.4f} percentage points. "
        f"{metrics['within_5_pp_percent']:.2f}% of predictions "
        f"were within 5 percentage points of actual resistance, "
        f"and {metrics['within_10_pp_percent']:.2f}% were "
        f"within 10 percentage points. "
        f"MAPE was {metrics['mape_percent']:.2f}% and "
        f"WAPE was {metrics['wape_percent']:.2f}%. "
        "These are historical forecasting evaluation results, "
        "not overall platform accuracy. "
        "No new independent validation observations were added. "
        "Scientific validation and source authorization "
        "remain pending. "
        "The results are not intended for clinical decisions."
    )
