from unittest.mock import Mock

from agent.fallback_service import FallbackService
from agent.schemas import AgentRequest, AgentResponse


def make_service(result):
    primary = Mock()
    primary.answer.return_value = result

    fallback = Mock()
    clock = Mock(return_value=1000.0)

    service = FallbackService(
        primary_service=primary,
        fallback_service=fallback,
        cooldown_seconds=300,
        clock=clock,
    )

    return service, primary, fallback, clock


def make_request():
    return AgentRequest(
        question="List available AMR data sources"
    )


def test_discovery_success():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="completed",
            answer="Available AMR data sources.",
        )
    )

    result = service.answer(make_request())

    assert result.status == "completed"
    primary.answer.assert_called_once()
    fallback.answer.assert_not_called()
    assert not service.get_status()["provider_cooldown_active"]


def test_discovery_provider_failure():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="error",
            answer="Gemini returned HTTP status 503.",
        )
    )

    result = service.answer(make_request())

    assert result.status == "not_ready"
    assert result.risk_level == "Unassessed"
    assert not result.evidence
    assert service.get_status()["provider_cooldown_active"]
    fallback.answer.assert_not_called()


def test_discovery_cooldown_blocks_repeated_calls():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="error",
            answer="Gemini returned HTTP status 503.",
        )
    )

    service.answer(make_request())
    result = service.answer(make_request())

    assert result.status == "not_ready"
    assert primary.answer.call_count == 1
    fallback.answer.assert_not_called()


def test_discovery_recovers_after_cooldown():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="error",
            answer="Gemini returned HTTP status 503.",
        )
    )

    service.answer(make_request())

    clock.return_value = 1301.0

    primary.answer.return_value = AgentResponse(
        status="completed",
        answer="Discovery service recovered.",
    )

    result = service.answer(make_request())

    assert result.status == "completed"
    assert primary.answer.call_count == 2
    assert not service.get_status()["provider_cooldown_active"]


def test_discovery_non_provider_error():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="error",
            answer="Data discovery evidence could not be verified.",
        )
    )

    result = service.answer(make_request())

    assert result.status == "error"
    assert not service.get_status()["provider_cooldown_active"]
    fallback.answer.assert_not_called()


def test_discovery_missing_configuration():
    service, primary, fallback, clock = make_service(
        AgentResponse(
            status="not_ready",
            answer="The AI provider is not configured.",
            limitations=[
                "Gemini API configuration is missing."
            ],
        )
    )

    result = service.answer(make_request())

    assert result.status == "not_ready"
    assert not result.evidence
    assert service.get_status()["provider_cooldown_active"]
    fallback.answer.assert_not_called()
