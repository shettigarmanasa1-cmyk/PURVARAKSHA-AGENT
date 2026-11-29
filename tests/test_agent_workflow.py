"""Tests for the Task 2 investigation workflow."""

import pytest

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.intent import (
    identify_intent,
    identify_intents,
)
from agent.mock_tools import build_mock_registry
from agent.planner import create_plan
from agent.schemas import AgentRequest, ToolResult
from agent.tool_registry import (
    ToolRegistry,
    ToolDefinition,
)


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Show dataset summary", "dataset_summary"),
        ("Calculate resistance", "resistance_analysis"),
        ("Show monthly trends", "trend_analysis"),
        ("Detect unusual spikes", "anomaly_detection"),
        ("Forecast future resistance", "forecasting"),
        ("Assess AMR risk", "risk_assessment"),
        ("Show early warnings", "early_warning"),
        ("Hello there", "general_question"),
    ],
)
def test_intent_identification(question, expected):

    assert identify_intent(question) == expected


def test_multiple_intents():

    intents = identify_intents(
        "Forecast resistance and assess risk."
    )

    assert "forecasting" in intents
    assert "risk_assessment" in intents


def test_plan_order():

    plan = create_plan(
        AgentRequest(
            question="Assess AMR risk.",
            dataset_id="demo_dataset",
        )
    )

    assert plan.tools == [
        "get_dataset_summary",
        "calculate_resistance",
        "analyze_trends",
        "detect_anomalies",
        "assess_risk",
    ]


def test_plan_limit():

    plan = create_plan(
        AgentRequest(
            question="Show early warnings.",
        ),
        AgentConfig(max_tool_calls=2),
    )

    assert len(plan.tools) == 2
    assert plan.truncated is True


def test_iteration_limit():

    plan = create_plan(
        AgentRequest(
            question="Show early warnings.",
        ),
        AgentConfig(max_iterations=2),
    )

    assert len(plan.tools) == 2
    assert plan.truncated is True


def test_general_question():

    agent = PurvarakshaAgent()

    result = agent.investigate(
        AgentRequest(question="Hello there")
    )

    assert result.status == "not_ready"
    assert result.tools_used == []


def test_missing_dataset():

    agent = PurvarakshaAgent()

    result = agent.investigate(
        AgentRequest(question="Analyze trends.")
    )

    assert result.status == "needs_data"
    assert result.tools_used == []


def test_mock_investigation():

    agent = PurvarakshaAgent(
        registry=build_mock_registry(),
    )

    result = agent.investigate(
        AgentRequest(
            question="Assess AMR risk.",
            dataset_id="demo_dataset",
        )
    )

    assert result.status == "completed"
    assert result.risk_level == "High"
    assert result.is_mock is True
    assert len(result.evidence) == 5


def test_mock_warning():

    agent = PurvarakshaAgent(
        registry=build_mock_registry(),
    )

    result = agent.investigate(
        AgentRequest(
            question="Show early warnings.",
            dataset_id="demo_dataset",
        )
    )

    assert result.status == "completed"
    assert "get_early_warnings" in result.tools_used


def test_unknown_dataset():

    agent = PurvarakshaAgent(
        registry=build_mock_registry(),
    )

    result = agent.investigate(
        AgentRequest(
            question="Analyze trends.",
            dataset_id="unknown_dataset",
        )
    )

    assert result.status == "not_ready"
    assert result.evidence == []
    assert result.risk_level == "Unassessed"


def test_default_registry_has_no_real_data():

    agent = PurvarakshaAgent()

    result = agent.investigate(
        AgentRequest(
            question="Assess AMR risk.",
            dataset_id="demo_dataset",
        )
    )

    assert result.status == "not_ready"
    assert result.evidence == []
    assert result.risk_level == "Unassessed"


def test_mock_disclosure():

    agent = PurvarakshaAgent(
        registry=build_mock_registry(),
    )

    result = agent.investigate(
        AgentRequest(
            question="Calculate resistance.",
            dataset_id="demo_dataset",
        )
    )

    assert result.is_mock is True
    assert "Demonstration" in result.answer
    assert any(
        "Not a real AMR" in item
        for item in result.limitations
    )


def test_partial_investigation():

    agent = PurvarakshaAgent(
        config=AgentConfig(max_tool_calls=2),
        registry=build_mock_registry(),
    )

    result = agent.investigate(
        AgentRequest(
            question="Assess AMR risk.",
            dataset_id="demo_dataset",
        )
    )

    assert result.status == "error"
    assert len(result.tools_used) == 2
    assert result.risk_level == "Unassessed"


def test_failed_dependency_stops_workflow():

    registry = ToolRegistry()

    def handler(**kwargs):

        return ToolResult(
            tool_name="get_dataset_summary",
            success=False,
            error="Dataset validation failed.",
        )

    registry.register(
        ToolDefinition(
            name="get_dataset_summary",
            description="Dataset validation test.",
            handler=handler,
        )
    )

    agent = PurvarakshaAgent(registry=registry)

    result = agent.investigate(
        AgentRequest(
            question="Assess AMR risk.",
            dataset_id="dataset_001",
        )
    )

    assert result.tools_used == [
        "get_dataset_summary"
    ]

    assert result.risk_level == "Unassessed"


def test_empty_evidence_rejected():

    registry = ToolRegistry()

    def handler(**kwargs):

        return ToolResult(
            tool_name="get_dataset_summary",
            success=True,
            data={},
        )

    registry.register(
        ToolDefinition(
            name="get_dataset_summary",
            description="Empty evidence test.",
            handler=handler,
        )
    )

    agent = PurvarakshaAgent(registry=registry)

    result = agent.investigate(
        AgentRequest(
            question="Show dataset summary.",
            dataset_id="dataset_001",
        )
    )

    assert result.status == "not_ready"
    assert result.evidence == []


def test_invalid_json_evidence():

    registry = ToolRegistry()

    def handler(**kwargs):

        return ToolResult(
            tool_name="get_dataset_summary",
            success=True,
            data={"percentage": float("nan")},
        )

    registry.register(
        ToolDefinition(
            name="get_dataset_summary",
            description="Invalid evidence test.",
            handler=handler,
        )
    )

    agent = PurvarakshaAgent(registry=registry)

    result = agent.investigate(
        AgentRequest(
            question="Show dataset summary.",
            dataset_id="dataset_001",
        )
    )

    assert result.status == "not_ready"
    assert result.evidence == []
