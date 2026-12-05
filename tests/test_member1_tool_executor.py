"""Security tests for Member 1 tool execution."""

import json
import pytest

from agent.member1_tool_executor import Member1ToolExecutor


@pytest.fixture
def executor():
    return Member1ToolExecutor()


def make_call(name, arguments):
    return {
        "id": "test_call",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        },
    }


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("get_data_service_status", {}),
        ("list_amr_data_sources", {}),
        ("get_amr_data_source", {"source_id": "who_glass"}),
        ("get_synthetic_data_quality", {}),
        ("get_synthetic_data_provenance", {}),
        ("get_synthetic_dataset_summary", {}),
    ],
)
def test_valid_tools(executor, name, arguments):
    result = executor.execute(make_call(name, arguments))
    assert result.success
    assert result.data


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("unknown_tool", {}),
        ("get_amr_data_source", {}),
        ("get_amr_data_source", {"source_id": "invalid"}),
        ("get_amr_data_source", {"source_id": 123}),
        ("get_data_service_status", {"file_path": ".env"}),
        ("get_data_service_status", {"dataset_id": "private"}),
        ("get_synthetic_dataset_summary", {"approve": True}),
        ("get_amr_data_source", {
            "source_id": "who_glass",
            "extra": True,
        }),
        ("get_data_service_status", []),
        ("get_data_service_status", None),
    ],
)
def test_invalid_arguments(executor, name, arguments):
    result = executor.execute(make_call(name, arguments))
    assert not result.success
    assert result.error


def test_invalid_json(executor):
    call = make_call("get_data_service_status", {})
    call["function"]["arguments"] = "invalid JSON"
    assert not executor.execute(call).success


def test_oversized_arguments(executor):
    call = make_call("get_data_service_status", {})
    call["function"]["arguments"] = "x" * 10001
    assert not executor.execute(call).success


def test_synthetic_safeguards(executor):
    result = executor.execute(
        make_call("get_synthetic_dataset_summary", {})
    )

    assert result.success
    assert result.is_mock
    assert result.data["analytics_approved"] is False
    assert result.data["repository_ingestion_approved"] is False
    assert result.data["production_approved"] is False
