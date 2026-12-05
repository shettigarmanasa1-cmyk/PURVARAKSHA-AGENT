import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.agent_api import create_app
from agent.data_repository import DatasetRepository


CASES = [
    ("What is the data service status?",
     "get_data_service_status", {}, False),

    ("List available AMR data sources",
     "list_amr_data_sources", {}, False),

    ("Tell me about WHO GLASS",
     "get_amr_data_source",
     {"source_id": "who_glass"}, False),

    ("Show synthetic data quality",
     "get_synthetic_data_quality", {}, True),

    ("Show synthetic data provenance",
     "get_synthetic_data_provenance", {}, True),

    ("Show synthetic dataset summary",
     "get_synthetic_dataset_summary", {}, True),
]


@pytest.mark.parametrize(
    "question,tool_name,arguments,is_mock",
    CASES,
)
def test_member1_discovery_api(
    question, tool_name, arguments, is_mock
):
    llm = Mock()
    llm.is_configured = True

    llm.complete.return_value = {
        "content": None,
        "tool_calls": [
            {
                "id": "api_test_call",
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

    app = create_app(
        repository=DatasetRepository(),
        llm_service=llm,
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/agent/chat",
            json={"question": question},
        )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "completed"
    assert tool_name in result["tools_used"]
    assert result["evidence"]
    assert result["risk_level"] == "Unassessed"
    assert result["is_mock"] is is_mock

    llm.complete.assert_called_once()


def test_discovery_api_without_provider():
    llm = Mock()
    llm.is_configured = False

    app = create_app(
        repository=DatasetRepository(),
        llm_service=llm,
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/agent/chat",
            json={
                "question": "List AMR data sources"
            },
        )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "not_ready"
    assert not result["evidence"]

    llm.complete.assert_not_called()
