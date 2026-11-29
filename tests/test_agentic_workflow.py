"""Tests for AI-driven analytical tool calling."""

import json

from unittest.mock import Mock

import pytest

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.llm_service import LLMServiceError
from agent.mock_tools import build_mock_registry
from agent.schemas import AgentRequest
from agent.tool_definitions import build_tool_definitions
from agent.tool_executor import ToolExecutor


def make_call(
    name="get_dataset_summary",
    dataset_id="demo_dataset",
    call_id="call_001",
):

    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps({
                "dataset_id": dataset_id,
            }),
        },
    }


def tool_response(*calls):

    return {
        "content": "",
        "tool_calls": list(calls),
        "finish_reason": "tool_calls",
    }


def final_response():

    return {
        "content": "Investigation completed.",
        "tool_calls": [],
        "finish_reason": "stop",
    }


def make_agent(responses, config=None):

    service = Mock()
    service.is_configured = True
    service.complete.side_effect = responses

    agent = PurvarakshaAgent(
        config=config,
        registry=build_mock_registry(),
        llm_service=service,
    )

    return agent, service


def request():

    return AgentRequest(
        question="Analyze AMR resistance.",
        dataset_id="demo_dataset",
    )


def test_tool_definitions():

    definitions = build_tool_definitions(
        build_mock_registry()
    )

    assert len(definitions) == 7

    for definition in definitions:

        assert definition["type"] == "function"

        parameters = definition["function"]["parameters"]

        assert parameters["required"] == ["dataset_id"]
        assert parameters["additionalProperties"] is False


def test_valid_execution():

    executor = ToolExecutor(
        build_mock_registry()
    )

    result = executor.execute(
        make_call(),
        "demo_dataset",
        "Show summary.",
    )

    assert result.success is True
    assert result.is_mock is True


def test_unknown_tool():

    executor = ToolExecutor(
        build_mock_registry()
    )

    result = executor.execute(
        make_call(name="unknown_tool"),
        "demo_dataset",
        "Show summary.",
    )

    assert result.success is False


def test_wrong_dataset():

    executor = ToolExecutor(
        build_mock_registry()
    )

    result = executor.execute(
        make_call(dataset_id="other_dataset"),
        "demo_dataset",
        "Show summary.",
    )

    assert result.success is False
    assert result.error == "Dataset access denied."


def test_invalid_json():

    executor = ToolExecutor(
        build_mock_registry()
    )

    call = make_call()

    call["function"]["arguments"] = "invalid json"

    result = executor.execute(
        call,
        "demo_dataset",
        "Show summary.",
    )

    assert result.success is False


def test_unsupported_arguments():

    executor = ToolExecutor(
        build_mock_registry()
    )

    call = make_call()

    call["function"]["arguments"] = json.dumps({
        "dataset_id": "demo_dataset",
        "unexpected": "value",
    })

    result = executor.execute(
        call,
        "demo_dataset",
        "Show summary.",
    )

    assert result.success is False


def test_multiple_tool_iterations():

    agent, service = make_agent([
        tool_response(make_call()),
        tool_response(make_call(
            name="calculate_resistance",
            call_id="call_002",
        )),
        final_response(),
    ])

    result = agent.investigate(request())

    assert result.status == "completed"
    assert len(result.evidence) == 2
    assert result.is_mock is True
    assert service.complete.call_count == 3


def test_tool_result_feedback():

    agent, service = make_agent([
        tool_response(make_call()),
        final_response(),
    ])

    result = agent.investigate(request())

    assert result.status == "completed"

    messages = (
        service.complete.call_args.kwargs["messages"]
    )

    tool_messages = [
        item for item in messages
        if item["role"] == "tool"
    ]

    assert len(tool_messages) == 1

    payload = json.loads(
        tool_messages[0]["content"]
    )

    assert payload["success"] is True
    assert payload["data"]["total_records"] == 100


def test_missing_dataset():

    agent, service = make_agent([])

    result = agent.investigate(
        AgentRequest(
            question="Analyze AMR resistance."
        )
    )

    assert result.status == "needs_data"
    service.complete.assert_not_called()


def test_no_evidence():

    agent, _ = make_agent([
        final_response()
    ])

    result = agent.investigate(request())

    assert result.status == "not_ready"
    assert result.risk_level == "Unassessed"


def test_tool_limit():

    agent, _ = make_agent(
        [
            tool_response(
                make_call(),
                make_call(
                    name="calculate_resistance",
                    call_id="call_002",
                ),
            )
        ],
        config=AgentConfig(max_tool_calls=1),
    )

    result = agent.investigate(request())

    assert result.status == "error"
    assert result.tools_used == []


def test_iteration_limit():

    agent, _ = make_agent(
        [tool_response(make_call())],
        config=AgentConfig(max_iterations=1),
    )

    result = agent.investigate(request())

    assert result.status == "error"
    assert len(result.evidence) == 1


def test_duplicate_call_id():

    agent, _ = make_agent([
        tool_response(make_call()),
        tool_response(make_call()),
    ])

    result = agent.investigate(request())

    assert result.status == "error"
    assert len(result.evidence) == 1


def test_provider_error():

    agent, _ = make_agent([
        LLMServiceError("API connection failed.")
    ])

    result = agent.investigate(request())

    assert result.status == "error"
    assert result.risk_level == "Unassessed"


def test_dataset_summary_required():

    agent, _ = make_agent([
        tool_response(make_call(
            name="calculate_resistance"
        ))
    ])

    result = agent.investigate(request())

    assert result.status == "error"
    assert result.evidence == []


def test_mock_disclosure():

    agent, _ = make_agent([
        tool_response(make_call()),
        final_response(),
    ])

    result = agent.investigate(request())

    assert result.is_mock is True
    assert "SYNTHETIC DEMONSTRATION" in result.answer


def test_risk_from_tool():

    agent, _ = make_agent([
        tool_response(make_call()),
        tool_response(make_call(
            name="assess_risk",
            call_id="call_002",
        )),
        final_response(),
    ])

    result = agent.investigate(request())

    assert result.status == "completed"
    assert result.risk_level == "High"
    assert result.is_mock is True


def test_agent_capabilities():

    agent, _ = make_agent([])

    capabilities = agent.get_capabilities()

    assert capabilities["llm_connected"] is True
    assert (
        capabilities["planning_method"]
        == "llm_tool_calling"
    )


def test_failed_tool_stops_workflow():

    agent, service = make_agent([
        tool_response(make_call(
            dataset_id="wrong_dataset"
        )),
        final_response(),
    ])

    result = agent.investigate(request())

    assert result.status == "error"
    assert service.complete.call_count == 1


def test_unconfigured_provider():

    agent, service = make_agent([])

    service.is_configured = False

    result = agent.investigate(request())

    assert result.status == "not_ready"
    service.complete.assert_not_called()
