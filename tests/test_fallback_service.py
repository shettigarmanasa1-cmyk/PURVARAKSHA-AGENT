"""Tests for provider failure and automatic fallback."""

from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from agent.data_demo import build_demo_repository
from agent.fallback_service import FallbackService
from agent.llm_service import LLMServiceError
from agent.schemas import AgentRequest, AgentResponse

from backend.agent_api import create_app


def request():

    return AgentRequest(
        question="Show resistance trends.",
        dataset_id="integration_demo",
    )


def completed():

    return AgentResponse(
        status="completed",
        answer="Investigation completed.",
        dataset_id="integration_demo",
    )


def failed(
    message="Gemini rate limit reached. Try again later.",
):

    return AgentResponse(
        status="error",
        answer="Investigation failed.",
        dataset_id="integration_demo",
        limitations=[message],
    )


def make_services(
    primary_result=None,
    fallback_result=None,
):

    primary = Mock()
    fallback = Mock()

    primary.answer.return_value = (
        primary_result
        if primary_result is not None
        else completed()
    )

    fallback.answer.return_value = (
        fallback_result
        if fallback_result is not None
        else completed()
    )

    return primary, fallback


def test_primary_success():

    primary, fallback = make_services()

    service = FallbackService(
        primary, fallback
    )

    result = service.answer(request())

    assert result.status == "completed"
    assert "fallback mode" not in result.answer

    fallback.answer.assert_not_called()


@pytest.mark.parametrize(
    "message",
    [
        "Gemini rate limit reached. Try again later.",
        "Gemini request timed out.",
        "Unable to connect to Gemini.",
        "Gemini authentication failed. Check the API key.",
        "Gemini returned HTTP status 503.",
    ],
)
def test_provider_failure_fallback(message):

    primary, fallback = make_services(
        primary_result=failed(message)
    )

    service = FallbackService(
        primary, fallback
    )

    result = service.answer(request())

    assert result.status == "completed"
    assert "Rule-based fallback mode" in result.answer

    fallback.answer.assert_called_once()


def test_analytical_failure_not_hidden():

    primary, fallback = make_services(
        primary_result=failed(
            "Invalid resistance calculation."
        )
    )

    service = FallbackService(
        primary, fallback
    )

    result = service.answer(request())

    assert result.status == "error"

    fallback.answer.assert_not_called()


def test_fallback_failure_preserved():

    primary, fallback = make_services(
        primary_result=failed(),
        fallback_result=failed(
            "Analytical module unavailable."
        ),
    )

    service = FallbackService(
        primary, fallback
    )

    result = service.answer(request())

    assert result.status == "error"


def test_cooldown_prevents_repeated_calls():

    primary, fallback = make_services(
        primary_result=failed()
    )

    service = FallbackService(
        primary, fallback
    )

    service.answer(request())
    service.answer(request())

    assert primary.answer.call_count == 1
    assert fallback.answer.call_count == 2


def test_provider_recovery():

    primary, fallback = make_services(
        primary_result=failed()
    )

    now = [100.0]

    service = FallbackService(
        primary,
        fallback,
        cooldown_seconds=300,
        clock=lambda: now[0],
    )

    service.answer(request())

    now[0] = 401.0

    primary.answer.return_value = completed()

    result = service.answer(request())

    assert result.status == "completed"
    assert primary.answer.call_count == 2
    assert fallback.answer.call_count == 1
    assert "fallback mode" not in result.answer


def test_cooldown_status():

    primary, fallback = make_services(
        primary_result=failed()
    )

    service = FallbackService(
        primary, fallback
    )

    service.answer(request())

    status = service.get_status()

    assert status["fallback_available"]
    assert status["provider_cooldown_active"]
    assert status["cooldown_remaining_seconds"] > 0


def test_general_question_during_cooldown():

    primary, fallback = make_services(
        primary_result=failed()
    )

    service = FallbackService(
        primary, fallback
    )

    service.answer(request())

    result = service.answer(
        AgentRequest(
            question="What is AMR?"
        )
    )

    assert result.status == "not_ready"
    assert result.evidence == []

    assert primary.answer.call_count == 1


def test_medical_question_no_fallback():

    primary, fallback = make_services()

    service = FallbackService(
        primary, fallback
    )

    service.answer(
        AgentRequest(
            question="Which antibiotic should I take?"
        )
    )

    fallback.answer.assert_not_called()


def test_api_fallback_end_to_end():

    provider = Mock()
    provider.is_configured = True

    provider.complete.side_effect = (
        LLMServiceError(
            "Gemini rate limit reached. Try again later."
        )
    )

    app = create_app(
        repository=build_demo_repository(),
        llm_service=provider,
    )

    with TestClient(app) as client:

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
        assert result["risk_level"] == "Unassessed"
        assert len(result["evidence"]) == 3
        assert "percentage points" in result["answer"]
        assert "Rule-based fallback mode" in result["answer"]

        assert {
            "get_dataset_summary",
            "calculate_resistance",
            "analyze_trends",
        }.issubset(result["tools_used"])

        health = client.get("/health").json()

        assert health["provider_cooldown_active"]


def test_api_fallback_missing_dataset():

    provider = Mock()
    provider.is_configured = True

    app = create_app(
        repository=build_demo_repository(),
        llm_service=provider,
    )

    with TestClient(app) as client:

        response = client.post(
            "/api/agent/chat",
            json={
                "question": "Show resistance trends.",
            },
        )

        assert response.json()["status"] == "needs_data"

        provider.complete.assert_not_called()
