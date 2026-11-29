"""Final evidence and backend integration tests."""

import json

from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from agent.analytics_adapter import build_analytics_registry
from agent.data_demo import build_demo_repository
from agent.data_repository import DatasetRepository
from agent.evidence_validator import validate_evidence
from agent.final_service import FinalAgentService
from agent.reference_analytics import build_reference_handlers
from agent.schemas import AgentRequest, AgentResponse, Evidence

from backend.agent_api import create_app


def request():

    return AgentRequest(
        question="Show resistance trends.",
        dataset_id="integration_demo",
    )


def valid_result():

    registry = build_analytics_registry(
        build_demo_repository(),
        build_reference_handlers(),
    )

    names = [
        "get_dataset_summary",
        "calculate_resistance",
        "analyze_trends",
    ]

    evidence = []

    for name in names:

        result = registry.execute(
            name,
            dataset_id="integration_demo",
        )

        assert result.success

        evidence.append(
            Evidence(
                source=name,
                description="Synthetic test evidence.",
                dataset_id="integration_demo",
                values=result.data,
            )
        )

    return AgentResponse(
        status="completed",
        answer="Investigation completed.",
        dataset_id="integration_demo",
        evidence=evidence,
        tools_used=names,
        is_mock=True,
    )


def test_valid_evidence():

    assert validate_evidence(
        request(), valid_result()
    ) == []


def test_missing_evidence():

    result = valid_result()
    result.evidence = []

    assert validate_evidence(request(), result)


def test_wrong_response_dataset():

    result = valid_result()
    result.dataset_id = "wrong_dataset"

    assert validate_evidence(request(), result)


def test_wrong_evidence_dataset():

    result = valid_result()
    result.evidence[0].dataset_id = "wrong_dataset"

    assert validate_evidence(request(), result)


def test_missing_required_tool():

    result = valid_result()
    result.evidence = result.evidence[:2]

    assert any(
        "analyze_trends" in item
        for item in validate_evidence(
            request(), result
        )
    )


def test_missing_summary():

    result = valid_result()
    result.evidence = result.evidence[1:]

    assert validate_evidence(request(), result)


def test_unexecuted_tool_evidence():

    result = valid_result()
    result.tools_used = []

    assert validate_evidence(request(), result)


def test_wrong_resistance_percentage():

    result = valid_result()

    result.evidence[1].values[
        "results"
    ][0]["resistance_percentage"] = 99

    assert "Invalid resistance calculation." in (
        validate_evidence(request(), result)
    )


def test_invalid_denominator():

    result = valid_result()

    result.evidence[1].values[
        "results"
    ][0]["tested_count"] = 0

    assert validate_evidence(request(), result)


def test_wrong_trend_change():

    result = valid_result()

    result.evidence[2].values[
        "results"
    ][0]["change_percentage_points"] = 50

    assert "Invalid trend calculation." in (
        validate_evidence(request(), result)
    )


def test_wrong_trend_direction():

    result = valid_result()

    result.evidence[2].values[
        "results"
    ][0]["direction"] = "decreasing"

    assert validate_evidence(request(), result)


def test_synthetic_provenance():

    result = valid_result()
    result.is_mock = False

    assert validate_evidence(request(), result)


def test_unsupported_risk():

    result = valid_result()
    result.risk_level = "High"

    assert validate_evidence(request(), result)


def test_nonfinite_evidence():

    result = valid_result()

    result.evidence[0].values[
        "invalid"
    ] = float("nan")

    assert validate_evidence(request(), result)


def test_final_verified_answer():

    chat = Mock()
    chat.answer.return_value = valid_result()

    service = FinalAgentService(chat)

    result = service.answer(request())

    assert result.status == "completed"
    assert "percentage points" in result.answer
    assert result.is_mock


def test_final_rejects_invalid_evidence():

    chat = Mock()

    result = valid_result()
    result.evidence = []

    chat.answer.return_value = result

    service = FinalAgentService(chat)

    final = service.answer(request())

    assert final.status == "error"
    assert final.risk_level == "Unassessed"
    assert final.evidence == []


def test_final_preserves_missing_data():

    chat = Mock()

    chat.answer.return_value = AgentResponse(
        status="needs_data",
        answer="Select a dataset.",
    )

    service = FinalAgentService(chat)

    result = service.answer(
        AgentRequest(
            question="Show resistance trends."
        )
    )

    assert result.status == "needs_data"


def make_provider():

    provider = Mock()
    provider.is_configured = True

    provider.generate_text.return_value = (
        "AMR means microbes no longer respond "
        "effectively to antimicrobial medicines."
    )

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

    provider.complete.side_effect = [
        tool_response(
            "get_dataset_summary", "call_1"
        ),
        tool_response(
            "calculate_resistance", "call_2"
        ),
        tool_response(
            "analyze_trends", "call_3"
        ),
        {
            "content": "Investigation completed.",
            "finish_reason": "stop",
            "tool_calls": [],
        },
    ]

    return provider


@pytest.fixture
def client():

    app = create_app(
        repository=build_demo_repository(),
        llm_service=make_provider(),
    )

    with TestClient(app) as test_client:

        yield test_client


def test_api_root(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["prototype"] is True


def test_api_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_api_capabilities(client):

    response = client.get(
        "/api/agent/capabilities"
    )

    assert response.status_code == 200

    assert "analyze_trends" in response.json()[
        "connected_analytical_tools"
    ]


def test_api_datasets(client):

    response = client.get(
        "/api/agent/datasets"
    )

    assert response.status_code == 200

    assert len(
        response.json()["datasets"]
    ) == 1


def test_api_dataset_summary(client):

    response = client.get(
        "/api/agent/datasets/integration_demo"
    )

    assert response.status_code == 200

    assert response.json()["data"][
        "total_records"
    ] == 6


def test_api_unknown_dataset(client):

    response = client.get(
        "/api/agent/datasets/unknown"
    )

    assert response.status_code == 404


def test_api_general_question(client):

    response = client.post(
        "/api/agent/chat",
        json={
            "question": "What is AMR?",
        },
    )

    assert response.status_code == 200

    assert response.json()["status"] == "completed"

    assert response.json()["evidence"] == []


def test_api_missing_dataset(client):

    response = client.post(
        "/api/agent/chat",
        json={
            "question": "Show resistance trends.",
        },
    )

    assert response.status_code == 200

    assert response.json()["status"] == "needs_data"


def test_api_invalid_question(client):

    response = client.post(
        "/api/agent/chat",
        json={
            "question": "",
        },
    )

    assert response.status_code == 422


def test_api_medical_request(client):

    response = client.post(
        "/api/agent/chat",
        json={
            "question": "Which antibiotic should I take?",
        },
    )

    assert response.status_code == 200

    assert "healthcare professional" in (
        response.json()["answer"]
    )


def test_api_end_to_end(client):

    response = client.post(
        "/api/agent/chat",
        json={
            "question": "Show resistance trends.",
            "dataset_id": "integration_demo",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "completed"
    assert result["is_mock"]
    assert len(result["evidence"]) == 3
    assert result["risk_level"] == "Unassessed"
    assert "percentage points" in result["answer"]


def test_api_empty_repository():

    app = create_app(
        repository=DatasetRepository(),
        llm_service=make_provider(),
    )

    with TestClient(app) as client:

        response = client.get(
            "/api/agent/datasets"
        )

        assert response.json()["datasets"] == []


def test_api_secret_not_exposed(client):

    response = client.get("/health")

    assert "api_key" not in response.json()


def test_api_cors(client):

    response = client.options(
        "/api/agent/chat",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == "http://localhost:5173"
