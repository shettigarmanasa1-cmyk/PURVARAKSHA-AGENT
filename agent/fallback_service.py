"""Automatic rule-based fallback for provider failures."""

from threading import Lock
from time import monotonic

from agent.schemas import AgentRequest, AgentResponse
from agent.question_router import classify_question


PROVIDER_FAILURES = (
    "rate limit",
    "timed out",
    "unable to connect to gemini",
    "gemini authentication failed",
    "gemini api configuration is missing",
    "gemini returned http status 500",
    "gemini returned http status 502",
    "gemini returned http status 503",
    "gemini returned http status 504",
)

FALLBACK_NOTICE = (
    "Rule-based fallback mode: Gemini is unavailable. "
    "This investigation uses Python analytical tools "
    "without LLM reasoning."
)


class FallbackService:

    def __init__(
        self,
        primary_service,
        fallback_service,
        cooldown_seconds=300,
        clock=monotonic,
    ):

        if cooldown_seconds <= 0:
            raise ValueError(
                "Cooldown must be positive."
            )

        self.primary_service = primary_service
        self.fallback_service = fallback_service
        self.cooldown_seconds = cooldown_seconds
        self.clock = clock

        self._blocked_until = 0.0
        self._lock = Lock()

    def _provider_failed(self, result):

        if result.status not in (
            "error", "not_ready"
        ):

            return False

        details = " ".join([
            result.answer,
            *result.limitations,
        ]).casefold()

        return any(
            marker in details
            for marker in PROVIDER_FAILURES
        )

    def _is_blocked(self):

        with self._lock:

            return (
                self.clock() < self._blocked_until
            )

    def _activate_cooldown(self):

        with self._lock:

            self._blocked_until = (
                self.clock()
                + self.cooldown_seconds
            )

    def get_status(self):

        with self._lock:

            remaining = max(
                0,
                self._blocked_until - self.clock(),
            )

        return {
            "fallback_available": True,
            "provider_cooldown_active": remaining > 0,
            "cooldown_remaining_seconds": round(
                remaining, 1
            ),
        }

    def _run_fallback(self, request):

        result = self.fallback_service.answer(
            request
        )

        limitations = list(
            dict.fromkeys([
                *result.limitations,
                FALLBACK_NOTICE,
            ])
        )

        return result.model_copy(
            update={
                "answer": (
                    FALLBACK_NOTICE
                    + "\n\n"
                    + result.answer
                ),
                "limitations": limitations,
            }
        )

    def answer(
        self,
        request: AgentRequest,
    ) -> AgentResponse:

        category = classify_question(
            request.question
        )

        if category == "dataset_question":

            if self._is_blocked():

                return self._run_fallback(
                    request
                )

            result = self.primary_service.answer(
                request
            )

            if not self._provider_failed(result):

                return result

            self._activate_cooldown()

            return self._run_fallback(
                request
            )

        if category == "data_discovery":

            if not self._is_blocked():

                result = self.primary_service.answer(
                    request
                )

                if not self._provider_failed(result):
                    return result

                self._activate_cooldown()

            return AgentResponse(
                status="not_ready",
                answer=(
                    "AMR data discovery is temporarily "
                    "unavailable because the AI provider "
                    "is unavailable. Please try again later."
                ),
                dataset_id=request.dataset_id,
                risk_level="Unassessed",
                limitations=[
                    "Gemini is unavailable.",
                    "No data discovery evidence was produced.",
                    "No surveillance dataset was analyzed.",
                ],
            )

        if category == "general_amr":

            if not self._is_blocked():

                result = self.primary_service.answer(
                    request
                )

                if not self._provider_failed(result):

                    return result

                self._activate_cooldown()

            return AgentResponse(
                status="not_ready",
                answer=(
                    "The AI educational assistant is "
                    "temporarily unavailable. "
                    "Dataset-based resistance analysis "
                    "can still be requested."
                ),
                dataset_id=request.dataset_id,
                limitations=[
                    "Gemini is unavailable.",
                    "No AI-generated educational "
                    "answer was produced.",
                ],
            )

        return self.primary_service.answer(
            request
        )
