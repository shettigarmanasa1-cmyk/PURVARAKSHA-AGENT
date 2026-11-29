"""Gemini LLM communication service."""

from typing import Any

from openai import (
    OpenAI,
    AuthenticationError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
)

from agent.llm_config import LLMConfig


GEMINI_BASE_URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/openai/"
)


class LLMServiceError(RuntimeError):
    """Safe error returned by the LLM service."""


class LLMService:

    def __init__(
        self,
        config: LLMConfig | None = None,
        client: Any = None,
    ):

        self.config = (
            config or LLMConfig.from_environment()
        )

        self.client = client

        if self.client is None and self.config.is_configured:

            self.client = OpenAI(
                api_key=self.config.api_key,
                base_url=GEMINI_BASE_URL,
                timeout=self.config.timeout_seconds,
                max_retries=0,
            )

    @property
    def is_configured(self) -> bool:

        return (
            self.config.is_configured
            and self.client is not None
        )

    def get_status(self) -> dict:

        return {
            "provider": "gemini",
            "model": self.config.model,
            "configured": self.is_configured,
        }

    def complete(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        tool_choice: str = "auto",
    ) -> dict:

        if not self.is_configured:
            raise LLMServiceError(
                "Gemini API configuration is missing."
            )

        if not isinstance(messages, list) or not messages:
            raise ValueError(
                "Messages must be a non-empty list."
            )

        valid_roles = {
            "system", "user", "assistant", "tool"
        }

        for message in messages:

            if not isinstance(message, dict):
                raise ValueError("Invalid message format.")

            if message.get("role") not in valid_roles:
                raise ValueError("Invalid message role.")

        arguments = {
            "model": self.config.model,
            "messages": messages,
        }

        if tools:
            arguments["tools"] = tools
            arguments["tool_choice"] = tool_choice

        try:

            response = self.client.chat.completions.create(
                **arguments
            )

        except AuthenticationError:
            raise LLMServiceError(
                "Gemini authentication failed. Check the API key."
            ) from None

        except RateLimitError:
            raise LLMServiceError(
                "Gemini rate limit reached. Try again later."
            ) from None

        except APITimeoutError:
            raise LLMServiceError(
                "Gemini request timed out."
            ) from None

        except APIConnectionError:
            raise LLMServiceError(
                "Unable to connect to Gemini."
            ) from None

        except APIStatusError as exc:
            raise LLMServiceError(
                f"Gemini returned HTTP status {exc.status_code}."
            ) from None

        if not response.choices:
            raise LLMServiceError(
                "Gemini returned no response choices."
            )

        choice = response.choices[0]
        message = choice.message

        content = (
            message.content.strip()
            if isinstance(message.content, str)
            else ""
        )

        tool_calls = []

        for call in getattr(
            message, "tool_calls", None
        ) or []:

            if hasattr(call, "model_dump"):

                tool_calls.append(
                    call.model_dump(
                        exclude_none=True
                    )
                )

            else:

                tool_calls.append({
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                })

        if not content and not tool_calls:
            raise LLMServiceError(
                "Gemini returned an empty response."
            )

        return {
            "content": content,
            "tool_calls": tool_calls,
            "finish_reason": choice.finish_reason,
            "model": self.config.model,
        }

    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:

        if not system_prompt.strip():
            raise ValueError(
                "System prompt cannot be empty."
            )

        if not user_prompt.strip():
            raise ValueError(
                "User prompt cannot be empty."
            )

        result = self.complete([
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ])

        if result["tool_calls"]:
            raise LLMServiceError(
                "Unexpected tool call in text-only request."
            )

        if result["finish_reason"] != "stop":
            raise LLMServiceError(
                "LLM response was not completed normally."
            )

        if not result["content"]:
            raise LLMServiceError(
                "No text response received."
            )

        return result["content"]
