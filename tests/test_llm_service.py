"""LLM integration tests without real API requests."""

from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from openai import (
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
)

from agent.llm_config import LLMConfig
from agent.llm_service import (
    LLMService,
    LLMServiceError,
)


def make_service(content="AMR explanation.", calls=None):

    client = Mock()

    message = SimpleNamespace(
        content=content,
        tool_calls=calls,
    )

    choice = SimpleNamespace(
        message=message,
        finish_reason="tool_calls" if calls else "stop",
    )

    client.chat.completions.create.return_value = (
        SimpleNamespace(choices=[choice])
    )

    service = LLMService(
        config=LLMConfig(api_key="mock_key"),
        client=client,
    )

    return service, client


def test_configuration():

    config = LLMConfig(api_key="mock_key")

    assert config.is_configured is True
    assert config.model == "gemini-3.5-flash-lite"


def test_secret_not_in_repr():

    config = LLMConfig(api_key="private_test_key")

    assert "private_test_key" not in repr(config)


def test_invalid_timeout():

    with pytest.raises(ValueError):

        LLMConfig(
            api_key="mock_key",
            timeout_seconds=0,
        )


def test_missing_configuration():

    service = LLMService(
        config=LLMConfig(api_key="")
    )

    assert service.is_configured is False

    with pytest.raises(LLMServiceError):

        service.generate_text(
            "System prompt",
            "User question",
        )


def test_text_response():

    service, client = make_service()

    result = service.generate_text(
        "You are an AMR assistant.",
        "Explain AMR.",
    )

    assert result == "AMR explanation."

    client.chat.completions.create.assert_called_once()


def test_correct_model():

    service, client = make_service()

    service.generate_text(
        "System prompt",
        "User question",
    )

    arguments = (
        client.chat.completions.create.call_args.kwargs
    )

    assert arguments["model"] == "gemini-3.5-flash-lite"


def test_empty_messages():

    service, _ = make_service()

    with pytest.raises(ValueError):

        service.complete([])


def test_invalid_role():

    service, _ = make_service()

    with pytest.raises(ValueError):

        service.complete([
            {
                "role": "invalid",
                "content": "Question",
            }
        ])


def test_empty_prompt():

    service, _ = make_service()

    with pytest.raises(ValueError):

        service.generate_text(
            "System prompt",
            " ",
        )


def test_empty_response():

    service, _ = make_service(content="")

    with pytest.raises(LLMServiceError):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_no_choices():

    service, client = make_service()

    client.chat.completions.create.return_value = (
        SimpleNamespace(choices=[])
    )

    with pytest.raises(LLMServiceError):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_authentication_error():

    service, client = make_service()

    response = httpx.Response(
        401,
        request=httpx.Request(
            "POST",
            "https://generativelanguage.googleapis.com",
        ),
    )

    client.chat.completions.create.side_effect = (
        AuthenticationError(
            "Invalid secret",
            response=response,
            body=None,
        )
    )

    with pytest.raises(
        LLMServiceError,
        match="authentication failed",
    ):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_rate_limit():

    service, client = make_service()

    response = httpx.Response(
        429,
        request=httpx.Request(
            "POST",
            "https://generativelanguage.googleapis.com",
        ),
    )

    client.chat.completions.create.side_effect = (
        RateLimitError(
            "Rate limit",
            response=response,
            body=None,
        )
    )

    with pytest.raises(
        LLMServiceError,
        match="rate limit",
    ):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_timeout():

    service, client = make_service()

    client.chat.completions.create.side_effect = (
        APITimeoutError(
            request=httpx.Request(
                "POST",
                "https://generativelanguage.googleapis.com",
            )
        )
    )

    with pytest.raises(
        LLMServiceError,
        match="timed out",
    ):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_connection_error():

    service, client = make_service()

    client.chat.completions.create.side_effect = (
        APIConnectionError(
            request=httpx.Request(
                "POST",
                "https://generativelanguage.googleapis.com",
            )
        )
    )

    with pytest.raises(
        LLMServiceError,
        match="Unable to connect",
    ):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_tool_call_response():

    call = SimpleNamespace(
        id="call_001",
        function=SimpleNamespace(
            name="analyze_trends",
            arguments='{"dataset_id":"demo_dataset"}',
        ),
    )

    service, client = make_service(
        content=None,
        calls=[call],
    )

    result = service.complete(
        messages=[
            {
                "role": "user",
                "content": "Analyze trends.",
            }
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "analyze_trends",
                    "description": "Analyze AMR trends.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "dataset_id": {
                                "type": "string"
                            }
                        },
                    },
                },
            }
        ],
    )

    assert len(result["tool_calls"]) == 1

    assert (
        result["tool_calls"][0]["function"]["name"]
        == "analyze_trends"
    )

    arguments = (
        client.chat.completions.create.call_args.kwargs
    )

    assert arguments["tool_choice"] == "auto"


def test_incomplete_text_response():

    service, client = make_service()

    client.chat.completions.create.return_value.choices[
        0
    ].finish_reason = "length"

    with pytest.raises(
        LLMServiceError,
        match="not completed normally",
    ):

        service.generate_text(
            "System prompt",
            "Question",
        )


def test_status_does_not_expose_key():

    service, _ = make_service()

    status = service.get_status()

    assert status["configured"] is True
    assert "api_key" not in status
    assert "mock_key" not in str(status)
