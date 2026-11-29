"""Verify fallback without consuming Gemini quota."""

from unittest.mock import Mock

from fastapi.testclient import TestClient

from agent.data_demo import build_demo_repository
from agent.llm_service import LLMServiceError
from backend.agent_api import create_app


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - FALLBACK CHECK")
    print("SYNTHETIC DATA ONLY")
    print("NO REAL GEMINI API REQUESTS")
    print("=" * 60)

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

        payload = {
            "question": "Show resistance trends.",
            "dataset_id": "integration_demo",
        }

        response = client.post(
            "/api/agent/chat",
            json=payload,
        )

        assert response.status_code == 200

        result = response.json()

        print("\n========== FALLBACK ANSWER ==========")
        print(result["answer"])

        print("\nStatus:", result["status"])
        print("Risk:", result["risk_level"])
        print("Tools:", result["tools_used"])
        print("Evidence:", len(result["evidence"]))

        assert result["status"] == "completed"
        assert result["is_mock"]
        assert result["risk_level"] == "Unassessed"
        assert len(result["evidence"]) == 3
        assert "Rule-based fallback mode" in result["answer"]

        print("\n========== COOLDOWN CHECK ==========")

        second = client.post(
            "/api/agent/chat",
            json=payload,
        )

        assert second.json()["status"] == "completed"

        assert provider.complete.call_count == 1

        print("Repeated provider calls prevented.")

        print("\n========== BACKEND HEALTH ==========")

        print(client.get("/health").json())

        print("\nOFFLINE FALLBACK INTEGRATION: SUCCESS")

        return 0


if __name__ == "__main__":
    raise SystemExit(main())
