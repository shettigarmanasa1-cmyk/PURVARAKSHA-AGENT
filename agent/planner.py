"""Create a bounded analytical investigation plan."""

from pydantic import BaseModel, Field

from agent.config import AgentConfig
from agent.intent import identify_intents
from agent.schemas import AgentRequest


INTENT_TOOLS = {
    "dataset_summary": [
        "get_dataset_summary",
    ],
    "resistance_analysis": [
        "calculate_resistance",
    ],
    "trend_analysis": [
        "calculate_resistance",
        "analyze_trends",
    ],
    "anomaly_detection": [
        "calculate_resistance",
        "analyze_trends",
        "detect_anomalies",
    ],
    "forecasting": [
        "calculate_resistance",
        "analyze_trends",
        "forecast_resistance",
    ],
    "risk_assessment": [
        "calculate_resistance",
        "analyze_trends",
        "detect_anomalies",
        "assess_risk",
    ],
    "early_warning": [
        "calculate_resistance",
        "analyze_trends",
        "detect_anomalies",
        "assess_risk",
        "get_early_warnings",
    ],
    "general_question": [],
}


TOOL_ORDER = [
    "get_dataset_summary",
    "calculate_resistance",
    "analyze_trends",
    "detect_anomalies",
    "forecast_resistance",
    "assess_risk",
    "get_early_warnings",
]


class InvestigationPlan(BaseModel):
    intents: list[str]
    tools: list[str] = Field(default_factory=list)
    requires_dataset: bool = False
    truncated: bool = False


def create_plan(
    request: AgentRequest,
    config: AgentConfig | None = None,
) -> InvestigationPlan:

    config = config or AgentConfig()
    intents = identify_intents(request.question)

    selected = set()

    for intent in intents:
        selected.update(INTENT_TOOLS.get(intent, []))

    if selected:
        selected.add("get_dataset_summary")

    ordered = [
        tool for tool in TOOL_ORDER
        if tool in selected
    ]

    limit = min(
        config.max_tool_calls,
        config.max_iterations,
    )

    return InvestigationPlan(
        intents=intents,
        tools=ordered[:limit],
        requires_dataset=bool(ordered),
        truncated=len(ordered) > limit,
    )
