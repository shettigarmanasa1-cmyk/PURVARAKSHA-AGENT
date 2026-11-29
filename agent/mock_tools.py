"""Synthetic analytical tools for workflow testing only."""

from copy import deepcopy

from agent.schemas import ToolResult
from agent.tool_registry import (
    ToolRegistry,
    ToolDefinition,
)


MOCK_DATASET_ID = "demo_dataset"


MOCK_RESULTS = {
    "get_dataset_summary": {
        "dataset_id": MOCK_DATASET_ID,
        "synthetic": True,
        "total_records": 100,
        "bacteria": ["Escherichia coli"],
        "antibiotics": ["Ciprofloxacin"],
    },

    "calculate_resistance": {
        "bacteria": "Escherichia coli",
        "antibiotic": "Ciprofloxacin",
        "tested_count": 100,
        "resistant_count": 35,
        "resistance_percentage": 35.0,
    },

    "analyze_trends": {
        "previous_percentage": 25.0,
        "current_percentage": 35.0,
        "change_percentage_points": 10.0,
        "direction": "increasing",
    },

    "detect_anomalies": {
        "anomaly_detected": True,
        "reason": "Synthetic resistance increase.",
    },

    "forecast_resistance": {
        "forecast_percentage": 38.0,
        "forecast_period": "Next demonstration period",
        "method": "Synthetic example",
        "validated_model": False,
    },

    "assess_risk": {
        "risk_level": "High",
        "reason": "Synthetic risk classification.",
        "clinically_validated": False,
    },

    "get_early_warnings": {
        "alerts": [
            {
                "severity": "High",
                "message": (
                    "Synthetic resistance increase "
                    "requires demonstration review."
                ),
            }
        ],
    },
}


def build_mock_registry() -> ToolRegistry:

    registry = ToolRegistry()

    def make_handler(tool_name):

        def handler(
            dataset_id: str,
            question: str = "",
        ) -> ToolResult:

            if dataset_id != MOCK_DATASET_ID:
                return ToolResult(
                    tool_name=tool_name,
                    success=False,
                    error="Mock dataset not found.",
                    is_mock=True,
                )

            return ToolResult(
                tool_name=tool_name,
                success=True,
                data=deepcopy(
                    MOCK_RESULTS[tool_name]
                ),
                is_mock=True,
            )

        return handler

    for name in MOCK_RESULTS:
        registry.register(
            ToolDefinition(
                name=name,
                description=(
                    f"Synthetic demonstration of {name}."
                ),
                handler=make_handler(name),
            )
        )

    return registry
