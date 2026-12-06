
"""Tests for Member 1 and Member 2 integration."""

import pytest

from agent.member1_adapter import Member1Adapter
from agent.schemas import ToolResult


@pytest.fixture
def adapter():
    return Member1Adapter()


def test_available_data_tools(adapter):
    assert len(adapter.list_tools()) == 6


@pytest.mark.parametrize(
    "tool_name, arguments",
    [
        ("get_data_service_status", {}),
        ("list_amr_data_sources", {}),
        ("get_amr_data_source", {"source_id": "who_glass"}),
        ("get_synthetic_data_quality", {}),
        ("get_synthetic_data_provenance", {}),
        ("get_synthetic_dataset_summary", {}),
    ],
)
def test_data_tool_execution(adapter, tool_name, arguments):
    result = adapter.execute(tool_name, arguments)

    assert isinstance(result, ToolResult)
    assert result.success
    assert result.tool_name == tool_name
    assert result.data


@pytest.mark.parametrize(
    "tool_name",
    [
        "get_synthetic_data_quality",
        "get_synthetic_data_provenance",
        "get_synthetic_dataset_summary",
    ],
)
def test_synthetic_data_label(adapter, tool_name):
    result = adapter.execute(tool_name, {})

    assert result.success
    assert result.is_mock


def test_invalid_tool(adapter):
    result = adapter.execute("invalid_tool", {})

    assert not result.success
    assert result.error


def test_invalid_source(adapter):
    result = adapter.execute(
        "get_amr_data_source",
        {"source_id": "invalid_source"},
    )

    assert not result.success
    assert result.error


def test_analytics_approval_not_bypassed(adapter):
    result = adapter.execute(
        "get_synthetic_dataset_summary",
        {},
    )

    assert result.success
    assert result.data["analytics_approved"] is False
    assert result.data["production_approved"] is False
    assert result.data["repository_ingestion_approved"] is False


def test_real_data_ingestion_disabled(adapter):
    result = adapter.execute(
        "get_data_service_status",
        {},
    )

    assert result.success
    assert result.data["automatic_real_data_ingestion"] is False


def test_synthetic_record_count(adapter):
    result = adapter.execute(
        "get_synthetic_dataset_summary",
        {},
    )

    assert result.success
    assert result.data["total_records"] == 6
    assert result.is_mock
