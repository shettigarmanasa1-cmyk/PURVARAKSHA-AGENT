"""Read-only local research evidence interface.

This interface is not a public endpoint and does not
register unapproved datasets with the live AI agent.
"""

import json
from pathlib import Path


REPORT_PATH = Path(
    "data/local/reports/day8_final_evaluation.json"
)

ALLOWED_TOOLS = (
    "get_research_evaluation_summary",
    "get_research_model_comparison",
    "get_research_error_analysis",
    "get_research_limitations",
)


def research_response(tool_name, *, report_path=REPORT_PATH):

    if tool_name not in ALLOWED_TOOLS:
        raise ValueError("Unsupported research tool.")

    report = json.loads(
        Path(report_path).read_text(
            encoding="utf-8-sig"
        )
    )

    if report.get("synthetic") is not False:
        raise ValueError("Expected real-data research report.")

    if report.get("evaluation_status") != "EXPLORATORY_REAL_DATA":
        raise ValueError("Unexpected evaluation status.")

    if report.get("production_approved") is not False:
        raise ValueError("Unexpected approval status.")

    if tool_name == "get_research_evaluation_summary":

        data = {
            "dataset_count": report["dataset_count"],
            "research_inventory_records": report[
                "research_inventory_records"
            ],
            "forecast_holdout_year": report[
                "forecast_holdout_year"
            ],
            "forecast_holdout_observations": report[
                "forecast_holdout_observations"
            ],
            "new_independent_holdout_observations": report[
                "new_independent_holdout_observations"
            ],
            "metrics": report["selected_model_metrics"],
        }

    elif tool_name == "get_research_model_comparison":

        data = {
            "models": report["model_comparison"],
            "deployment_model_selected": False,
        }

    elif tool_name == "get_research_error_analysis":

        data = {
            "resistance_bands": report[
                "resistance_band_analysis"
            ],
            "selection_distribution": report[
                "model_selection_distribution"
            ],
        }

    else:

        data = {
            "limitations": report["limitations"],
            "risk_accuracy": None,
            "anomaly_accuracy": None,
            "early_warning_accuracy": None,
            "live_agent_accuracy": None,
        }

    response = {
        "success": True,
        "tool": tool_name,
        "source": "Local real-world research evaluation",
        "synthetic": False,
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "scientific_validation_completed": False,
        "source_authorization_verified": False,
        "production_approved": False,
        "clinical_use": False,
        "data": data,
    }

    json.dumps(
        response,
        allow_nan=False,
    )

    return response
