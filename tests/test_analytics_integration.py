"""Tests for analytical integration."""

import json

from unittest.mock import Mock

import pytest

from agent.analytics_adapter import (
    AnalyticsAdapter,
    build_analytics_registry,
)

from agent.core import PurvarakshaAgent

from agent.data_demo import (
    build_demo_payload,
    build_demo_repository,
)

from agent.data_repository import DatasetRepository

from agent.reference_analytics import (
    calculate_resistance,
    analyze_trends,
    build_reference_handlers,
)

from agent.schemas import AgentRequest


def make_registry():

    return build_analytics_registry(
        build_demo_repository(),
        build_reference_handlers(),
    )


def get_dataset():

    return build_demo_repository().get(
        "integration_demo"
    )


def test_resistance_calculation():

    result = calculate_resistance(
        get_dataset()
    )

    assert result["result_count"] == 6


def test_correct_resistance_percentage():

    result = calculate_resistance(
        get_dataset()
    )

    row = next(
        item for item in result["results"]
        if item["bacteria"] == "Escherichia coli"
        and item["period"] == "2026-01-01"
    )

    assert row["resistance_percentage"] == 25.0


def test_intermediate_not_resistant():

    result = calculate_resistance(
        get_dataset()
    )

    row = result["results"][0]

    assert row["intermediate_count"] == 5

    assert row["resistance_percentage"] == (
        row["resistant_count"]
        / row["tested_count"]
        * 100
    )


def test_trend_count():

    result = analyze_trends(
        get_dataset()
    )

    assert result["result_count"] == 2


def test_trend_change():

    result = analyze_trends(
        get_dataset()
    )

    assert all(
        row["change_percentage_points"] == 10.0
        for row in result["results"]
    )


def test_trend_direction():

    result = analyze_trends(
        get_dataset()
    )

    assert all(
        row["direction"] == "increasing"
        for row in result["results"]
    )


def test_single_period():

    payload = build_demo_payload()

    payload["records"] = [
        payload["records"][0]
    ]

    repository = DatasetRepository()

    dataset = repository.ingest(
        payload
    )

    result = analyze_trends(dataset)

    assert (
        result["results"][0]["status"]
        == "insufficient_data"
    )


def test_unknown_ast_standard():

    payload = build_demo_payload()

    for record in payload["records"]:

        record["ast_standard"] = "Unknown"

    repository = DatasetRepository()

    dataset = repository.ingest(
        payload
    )

    result = analyze_trends(dataset)

    assert all(
        row["status"] == "insufficient_data"
        for row in result["results"]
    )


def test_registry_tools():

    registry = make_registry()

    assert len(registry.list_tools()) == 7


def test_dataset_summary():

    result = make_registry().execute(
        "get_dataset_summary",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.data["total_records"] == 6


def test_resistance_adapter():

    result = make_registry().execute(
        "calculate_resistance",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.is_mock
    assert result.data["result_count"] == 6


def test_trend_adapter():

    result = make_registry().execute(
        "analyze_trends",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.data["result_count"] == 2


@pytest.mark.parametrize(
    "tool_name",
    [
        "detect_anomalies",
        "forecast_resistance",
        "assess_risk",
        "get_early_warnings",
    ],
)
def test_unavailable_modules(tool_name):

    result = make_registry().execute(
        tool_name,
        dataset_id="integration_demo",
    )

    assert not result.success
    assert result.data == {}


def test_unknown_dataset():

    result = make_registry().execute(
        "calculate_resistance",
        dataset_id="unknown",
    )

    assert not result.success


def test_unknown_handler_rejected():

    with pytest.raises(ValueError):

        AnalyticsAdapter(
            build_demo_repository(),
            {"unknown": lambda **kwargs: {}},
        )


def test_invalid_handler_rejected():

    with pytest.raises(TypeError):

        AnalyticsAdapter(
            build_demo_repository(),
            {"assess_risk": "invalid"},
        )


def test_external_handler():

    def anomaly_handler(dataset, question):

        return {
            "anomalies": [],
            "method": "synthetic test handler",
        }

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "detect_anomalies": anomaly_handler,
        },
    )

    result = registry.execute(
        "detect_anomalies",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.is_mock


def test_invalid_risk_level():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "assess_risk": lambda **kwargs: {
                "risk_level": "Extreme",
            },
        },
    )

    result = registry.execute(
        "assess_risk",
        dataset_id="integration_demo",
    )

    assert not result.success


def test_risk_requires_evidence():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "assess_risk": lambda **kwargs: {
                "risk_level": "High",
            },
        },
    )

    result = registry.execute(
        "assess_risk",
        dataset_id="integration_demo",
    )

    assert not result.success


def test_supported_risk_contract():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "assess_risk": lambda **kwargs: {
                "risk_level": "High",
                "method": "Synthetic contract test",
                "reasons": [
                    "Synthetic test reason",
                ],
            },
        },
    )

    result = registry.execute(
        "assess_risk",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.is_mock


def test_invalid_json_evidence():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "forecast_resistance": lambda **kwargs: {
                "prediction": float("nan"),
            },
        },
    )

    result = registry.execute(
        "forecast_resistance",
        dataset_id="integration_demo",
    )

    assert not result.success


def test_empty_analytical_result():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "detect_anomalies": lambda **kwargs: {},
        },
    )

    result = registry.execute(
        "detect_anomalies",
        dataset_id="integration_demo",
    )

    assert not result.success


def test_handler_exception():

    def broken_handler(dataset, question):

        raise RuntimeError("Private internal error")

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "analyze_trends": broken_handler,
        },
    )

    result = registry.execute(
        "analyze_trends",
        dataset_id="integration_demo",
    )

    assert not result.success

    assert result.error == (
        "Analytical execution failed."
    )


def test_synthetic_provenance():

    registry = build_analytics_registry(
        build_demo_repository(),
        {
            "detect_anomalies": lambda **kwargs: {
                "synthetic": False,
                "anomalies": [],
            },
        },
    )

    result = registry.execute(
        "detect_anomalies",
        dataset_id="integration_demo",
    )

    assert result.is_mock
    assert result.data["synthetic"] is True


def test_agent_analytical_integration():

    service = Mock()

    service.is_configured = True

    def tool_response(name, call_id):

        return {
            "content": "",
            "finish_reason": "tool_calls",
            "tool_calls": [
                {
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps({
                            "dataset_id": "integration_demo",
                        }),
                    },
                }
            ],
        }

    service.complete.side_effect = [
        tool_response(
            "get_dataset_summary",
            "call_1",
        ),
        tool_response(
            "calculate_resistance",
            "call_2",
        ),
        tool_response(
            "analyze_trends",
            "call_3",
        ),
        {
            "content": "Investigation completed.",
            "finish_reason": "stop",
            "tool_calls": [],
        },
    ]

    agent = PurvarakshaAgent(
        registry=make_registry(),
        llm_service=service,
    )

    result = agent.investigate(
        AgentRequest(
            question="Analyze resistance trends.",
            dataset_id="integration_demo",
        )
    )

    assert result.status == "completed"

    assert len(result.evidence) == 3

    assert result.is_mock

    assert result.risk_level == "Unassessed"
