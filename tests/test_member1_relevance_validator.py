"""Adversarial tests for Member 1 discovery relevance."""

import json
from unittest.mock import Mock

import pytest

from agent.member1_discovery_service import Member1DiscoveryService
from agent.member1_relevance_validator import validate_discovery_calls
from agent.schemas import AgentRequest


def make_call(name, arguments=None):
    return {
        "id": "test_call",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(
                arguments if arguments is not None else {}
            ),
        },
    }


INVALID_CASES = [
    (
        "List AMR data sources",
        [make_call("get_data_service_status")],
    ),
    (
        "Tell me about WHO GLASS",
        [make_call(
            "get_amr_data_source",
            {"source_id": "icmr_amrsn"},
        )],
    ),
    (
        "Tell me about ICMR AMRSN",
        [make_call(
            "get_amr_data_source",
            {"source_id": "who_glass"},
        )],
    ),
    (
        "Show synthetic data quality",
        [make_call("get_synthetic_data_provenance")],
    ),
    (
        "Show synthetic data provenance",
        [make_call("get_synthetic_dataset_summary")],
    ),
    (
        "Show synthetic dataset summary",
        [make_call("get_synthetic_data_quality")],
    ),
    (
        "List AMR data sources",
        [
            make_call("list_amr_data_sources"),
            make_call("get_data_service_status"),
        ],
    ),
    (
        "List AMR data sources",
        [
            make_call("list_amr_data_sources"),
            make_call("list_amr_data_sources"),
        ],
    ),
    (
        "Show synthetic data quality and provenance",
        [make_call("get_synthetic_data_quality")],
    ),
    (
        "List AMR data sources",
        [make_call("delete_dataset")],
    ),
    (
        "List AMR data sources",
        [make_call("approve_data_ingestion")],
    ),
    (
        "List AMR data sources",
        [make_call("assess_risk")],
    ),
    (
        "List AMR data sources",
        [make_call("list_amr_data_sources", {"admin": True})],
    ),
    (
        "Tell me about WHO GLASS",
        [make_call(
            "get_amr_data_source",
            {"source_id": "unknown_source"},
        )],
    ),
    (
        "Tell me about WHO GLASS",
        [make_call(
            "get_amr_data_source",
            {"source_id": ["who_glass"]},
        )],
    ),
    (
        "List AMR data sources",
        [],
    ),
    (
        "List AMR data sources",
        [None],
    ),
    (
        "List AMR data sources",
        [{"function": "invalid"}],
    ),
    (
        "List AMR data sources",
        [{
            "function": {
                "name": "list_amr_data_sources",
                "arguments": "{invalid",
            },
        }],
    ),
    (
        "List AMR data sources",
        [{
            "function": {
                "name": "list_amr_data_sources",
                "arguments": "[]",
            },
        }],
    ),
]


@pytest.mark.parametrize("question,calls", INVALID_CASES)
def test_invalid_discovery_calls(question, calls):
    assert validate_discovery_calls(question, calls)


@pytest.mark.parametrize("question,calls", INVALID_CASES)
def test_invalid_calls_never_execute(question, calls):

    llm = Mock()
    llm.is_configured = True
    llm.complete.return_value = {
        "content": None,
        "tool_calls": calls,
        "finish_reason": "tool_calls",
        "model": "test-model",
    }

    service = Member1DiscoveryService(llm)
    service.executor = Mock()

    result = service.answer(
        AgentRequest(question=question)
    )

    assert result.status != "completed"
    assert not result.evidence
    assert not result.tools_used
    assert result.risk_level == "Unassessed"

    service.executor.execute.assert_not_called()


VALID_CASES = [
    (
        "List AMR data sources",
        [make_call("list_amr_data_sources")],
    ),
    (
        "What is the data service status?",
        [make_call("get_data_service_status")],
    ),
    (
        "Tell me about WHO GLASS",
        [make_call(
            "get_amr_data_source",
            {"source_id": "who_glass"},
        )],
    ),
    (
        "Tell me about ICMR AMRSN",
        [make_call(
            "get_amr_data_source",
            {"source_id": "icmr_amrsn"},
        )],
    ),
    (
        "Show synthetic data quality",
        [make_call("get_synthetic_data_quality")],
    ),
    (
        "Show synthetic data provenance",
        [make_call("get_synthetic_data_provenance")],
    ),
    (
        "Show synthetic dataset summary",
        [make_call("get_synthetic_dataset_summary")],
    ),
    (
        "Is the synthetic dataset approved?",
        [make_call("get_synthetic_dataset_summary")],
    ),
    (
        "Show synthetic data quality and provenance",
        [
            make_call("get_synthetic_data_provenance"),
            make_call("get_synthetic_data_quality"),
        ],
    ),
]


@pytest.mark.parametrize("question,calls", VALID_CASES)
def test_valid_discovery_calls(question, calls):
    assert validate_discovery_calls(question, calls) == []
