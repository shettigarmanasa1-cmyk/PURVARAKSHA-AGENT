import json
from unittest.mock import Mock

import pytest

from agent.member1_discovery_service import Member1DiscoveryService
from agent.schemas import AgentRequest


CASES = [
    (
        "What is the data service status?",
        "get_data_service_status",
        {},
        False,
    ),
    (
        "List available AMR data sources",
        "list_amr_data_sources",
        {},
        False,
    ),
    (
        "Tell me about WHO GLASS",
        "get_amr_data_source",
        {"source_id": "who_glass"},
        False,
    ),
    (
        "Show synthetic data quality",
        "get_synthetic_data_quality",
        {},
        True,
    ),
    (
        "Show synthetic data provenance",
        "get_synthetic_data_provenance",
        {},
        True,
    ),
    (
        "Show synthetic dataset summary",
        "get_synthetic_dataset_summary",
        {},
        True,
    ),
]


def make_llm(tool_name, arguments):
    llm = Mock()
    llm.is_configured = True

    llm.complete.return_value = {
        "content": None,
        "tool_calls": [
            {
                "id": "test_call_1",
                "type": "function",
                "function": {
                    "name": tool_name,
                    "arguments": json.dumps(arguments),
                },
            }
        ],
        "finish_reason": "tool_calls",
        "model": "test-model",
    }

    return llm


@pytest.mark.parametrize(
    "question,tool_name,arguments,is_mock",
    CASES,
)
def test_discovery_tools(
    question, tool_name, arguments, is_mock
):
    llm = make_llm(tool_name, arguments)
    service = Member1DiscoveryService(llm)

    result = service.answer(
        AgentRequest(question=question)
    )

    assert result.status == "completed"
    assert tool_name in result.tools_used
    assert result.evidence
    assert result.risk_level == "Unassessed"
    assert result.is_mock is is_mock

    llm.complete.assert_called_once()


def test_unconfigured_llm():
    llm = Mock()
    llm.is_configured = False

    service = Member1DiscoveryService(llm)

    result = service.answer(
        AgentRequest(question="List AMR data sources")
    )

    assert result.status == "not_ready"
    llm.complete.assert_not_called()


def test_unknown_tool_rejected():
    llm = make_llm("unauthorized_tool", {})
    service = Member1DiscoveryService(llm)

    result = service.answer(
        AgentRequest(question="List AMR data sources")
    )

    assert result.status != "completed"
    assert not result.evidence


def test_invalid_source_rejected():
    llm = make_llm(
        "get_amr_data_source",
        {"source_id": "unknown_source"},
    )

    service = Member1DiscoveryService(llm)

    result = service.answer(
        AgentRequest(question="Show AMR data source")
    )

    assert result.status != "completed"
    assert not result.evidence


def test_no_tool_calls_rejected():
    llm = Mock()
    llm.is_configured = True

    llm.complete.return_value = {
        "content": "Unsupported discovery answer",
        "tool_calls": [],
        "finish_reason": "stop",
        "model": "test-model",
    }

    service = Member1DiscoveryService(llm)

    result = service.answer(
        AgentRequest(question="List AMR data sources")
    )

    assert result.status != "completed"
    assert not result.evidence
