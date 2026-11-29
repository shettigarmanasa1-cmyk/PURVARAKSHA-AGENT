"""Perform a real Gemini API connection test."""

from agent.llm_service import (
    LLMService,
    LLMServiceError,
)


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - GEMINI CONNECTION CHECK")
    print("=" * 60)

    try:

        service = LLMService()

        status = service.get_status()

        print("Provider:", status["provider"])
        print("Model:", status["model"])
        print("Configured:", status["configured"])

        if not service.is_configured:
            print("LLM CONNECTION: FAILED")
            print("Missing Gemini API configuration.")
            return 1

        answer = service.generate_text(
            system_prompt=(
                "You are an AMR surveillance assistant. "
                "Answer briefly and accurately. "
                "Do not provide individual medical advice."
            ),
            user_prompt=(
                "Explain antimicrobial resistance "
                "in two simple sentences."
            ),
        )

        print("\nAI Response:")
        print(answer)

        print("\nLLM CONNECTION: SUCCESS")

        return 0

    except (LLMServiceError, ValueError) as exc:

        print("LLM CONNECTION: FAILED")
        print(str(exc))

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
