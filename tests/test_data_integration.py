"""Tests for AMR data pipeline integration."""

from unittest.mock import Mock

import pytest

from pydantic import ValidationError

from agent.core import PurvarakshaAgent
from agent.data_contract import AMRDataset
from agent.data_repository import (
    DatasetRepository,
    DatasetNotFoundError,
)
from agent.data_adapter import build_data_registry
from agent.data_demo import (
    build_demo_payload,
    build_demo_repository,
)
from agent.schemas import AgentRequest


def test_valid_dataset():

    dataset = AMRDataset.model_validate(
        build_demo_payload()
    )

    assert len(dataset.records) == 6


def test_empty_dataset():

    payload = build_demo_payload()
    payload["records"] = []

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_negative_resistant_count():

    payload = build_demo_payload()

    payload["records"][0][
        "resistant_count"
    ] = -1

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_invalid_tested_count():

    payload = build_demo_payload()

    payload["records"][0][
        "tested_count"
    ] = 0

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_invalid_count_total():

    payload = build_demo_payload()

    payload["records"][0][
        "resistant_count"
    ] = 999

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_missing_bacteria():

    payload = build_demo_payload()

    payload["records"][0]["bacteria"] = " "

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_invalid_period():

    payload = build_demo_payload()

    payload["records"][0]["period"] = "invalid"

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_duplicate_record():

    payload = build_demo_payload()

    payload["records"].append(
        payload["records"][0].copy()
    )

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_invalid_dataset_id():

    payload = build_demo_payload()

    payload["dataset_id"] = "../private"

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_unexpected_patient_field():

    payload = build_demo_payload()

    payload["records"][0][
        "patient_name"
    ] = "Example"

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_repository_ingestion():

    repository = DatasetRepository()

    repository.ingest(
        build_demo_payload()
    )

    assert repository.exists(
        "integration_demo"
    )


def test_repository_retrieval():

    repository = build_demo_repository()

    dataset = repository.get(
        "integration_demo"
    )

    assert dataset.is_synthetic
    assert len(dataset.records) == 6


def test_unknown_dataset():

    repository = build_demo_repository()

    with pytest.raises(DatasetNotFoundError):

        repository.get("unknown")


def test_duplicate_dataset_id():

    repository = build_demo_repository()

    with pytest.raises(ValueError):

        repository.ingest(
            build_demo_payload()
        )


def test_list_datasets():

    repository = build_demo_repository()

    datasets = repository.list_datasets()

    assert len(datasets) == 1

    assert datasets[0][
        "total_records"
    ] == 6


def test_data_registry():

    registry = build_data_registry(
        build_demo_repository()
    )

    assert len(registry.list_tools()) == 7


def test_dataset_summary():

    registry = build_data_registry(
        build_demo_repository()
    )

    result = registry.execute(
        "get_dataset_summary",
        dataset_id="integration_demo",
    )

    assert result.success
    assert result.is_mock

    assert result.data["total_records"] == 6

    assert len(result.data["bacteria"]) == 2

    assert len(result.data["antibiotics"]) == 2


def test_summary_periods():

    registry = build_data_registry(
        build_demo_repository()
    )

    result = registry.execute(
        "get_dataset_summary",
        dataset_id="integration_demo",
    )

    assert (
        result.data["period_start"]
        == "2026-01-01"
    )

    assert (
        result.data["period_end"]
        == "2026-03-01"
    )


def test_summary_unknown_dataset():

    registry = build_data_registry(
        build_demo_repository()
    )

    result = registry.execute(
        "get_dataset_summary",
        dataset_id="unknown",
    )

    assert result.success is False


def test_unconnected_analytics():

    registry = build_data_registry(
        build_demo_repository()
    )

    result = registry.execute(
        "calculate_resistance",
        dataset_id="integration_demo",
    )

    assert result.success is False
    assert result.data == {}


def test_unknown_ast_standard_warning():

    payload = build_demo_payload()

    payload["records"][0][
        "ast_standard"
    ] = "Unknown"

    repository = DatasetRepository()

    repository.ingest(payload)

    registry = build_data_registry(
        repository
    )

    result = registry.execute(
        "get_dataset_summary",
        dataset_id="integration_demo",
    )

    assert result.success

    assert any(
        "unknown" in item.lower()
        for item in result.data["limitations"]
    )


def test_fractional_count_rejected():

    payload = build_demo_payload()

    payload["records"][0][
        "tested_count"
    ] = 100.5

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_synthetic_label_required():

    payload = build_demo_payload()

    del payload["is_synthetic"]

    with pytest.raises(ValidationError):

        AMRDataset.model_validate(payload)


def test_agent_data_integration():

    service = Mock()

    service.is_configured = True

    service.complete.side_effect = [
        {
            "content": "",
            "finish_reason": "tool_calls",
            "tool_calls": [
                {
                    "id": "call_data_001",
                    "type": "function",
                    "function": {
                        "name": "get_dataset_summary",
                        "arguments": (
                            '{"dataset_id":'
                            '"integration_demo"}'
                        ),
                    },
                }
            ],
        },
        {
            "content": "Dataset retrieved.",
            "finish_reason": "stop",
            "tool_calls": [],
        },
    ]

    agent = PurvarakshaAgent(
        registry=build_data_registry(
            build_demo_repository()
        ),
        llm_service=service,
    )

    result = agent.investigate(
        AgentRequest(
            question="Show dataset summary.",
            dataset_id="integration_demo",
        )
    )

    assert result.status == "completed"

    assert result.is_mock is True

    assert len(result.evidence) == 1

    assert (
        result.evidence[0].values["total_records"]
        == 6
    )


def test_invalid_data_not_stored():

    repository = DatasetRepository()

    payload = build_demo_payload()

    payload["records"][0][
        "resistant_count"
    ] = -5

    with pytest.raises(ValidationError):

        repository.ingest(payload)

    assert repository.list_datasets() == []
