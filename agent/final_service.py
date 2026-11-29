"""Final verification layer for AMR chatbot responses."""

from agent.answer_builder import build_readable_answer
from agent.chat_service import ChatService
from agent.evidence_validator import validate_evidence
from agent.question_router import classify_question
from agent.schemas import AgentRequest, AgentResponse


class FinalAgentService:

    def __init__(self, chat_service: ChatService):

        self.chat_service = chat_service

    def answer(
        self,
        request: AgentRequest,
    ) -> AgentResponse:

        result = self.chat_service.answer(
            request
        )

        category = classify_question(
            request.question
        )

        if result.status != "completed":

            return result

        if category != "dataset_question":

            return result

        errors = validate_evidence(
            request,
            result,
        )

        if errors:

            return AgentResponse(
                status="error",
                answer=(
                    "The investigation could not be verified "
                    "or did not collect all required evidence. "
                    "No confirmed analytical conclusion is available."
                ),
                dataset_id=request.dataset_id,
                risk_level="Unassessed",
                tools_used=result.tools_used,
                is_mock=result.is_mock,
                limitations=errors,
            )

        limitations = [
            item
            for item in result.limitations
            if item != "AI narrative validation is pending."
        ]

        limitations.append(
            "Evidence passed structural and numerical checks. "
            "Scientific validity and source accuracy require review."
        )

        verified = result.model_copy(
            update={
                "limitations": list(
                    dict.fromkeys(limitations)
                ),
            }
        )

        return verified.model_copy(
            update={
                "answer": build_readable_answer(
                    verified
                ),
            }
        )
