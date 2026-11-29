"""End-to-end check through the FastAPI application."""

from fastapi.testclient import TestClient

from agent.data_demo import build_demo_repository
from agent.llm_service import LLMService
from backend.agent_api import create_app


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - FINAL INTEGRATION")
    print("SYNTHETIC DEMONSTRATION DATA ONLY")
    print("=" * 60)

    service = LLMService()

    if not service.is_configured:

        print("Gemini is not configured.")
        return 1

    app = create_app(
        repository=build_demo_repository(),
        llm_service=service,
    )

    with TestClient(app) as client:

        health = client.get("/health")

        assert health.status_code == 200

        print("\nHEALTH CHECK")
        print(health.json())

        datasets = client.get(
            "/api/agent/datasets"
        )

        assert datasets.status_code == 200

        print("\nDATASET CHECK")
        print(datasets.json())

        summary = client.get(
            "/api/agent/datasets/integration_demo"
        )

        assert summary.status_code == 200
        assert summary.json()["success"]

        print("\nDATASET SUMMARY: SUCCESS")

        response = client.post(
            "/api/agent/chat",
            json={
                "question": (
                    "Show resistance trends in this dataset. "
                    "Retrieve the dataset summary first, "
                    "then calculate resistance and analyze trends."
                ),
                "dataset_id": "integration_demo",
            },
        )

        assert response.status_code == 200

        result = response.json()

        print("\nFINAL AGENT RESPONSE")
        print(result["answer"])

        print("\nStatus:", result["status"])
        print("Risk:", result["risk_level"])
        print("Tools:", result["tools_used"])
        print("Evidence:", len(result["evidence"]))

        sources = {
            item["source"]
            for item in result["evidence"]
        }

        required = {
            "get_dataset_summary",
            "calculate_resistance",
            "analyze_trends",
        }

        success = (
            result["status"] == "completed"
            and result["is_mock"]
            and required.issubset(sources)
            and result["risk_level"] == "Unassessed"
            and "percentage points" in result["answer"]
            and any(
                "structural and numerical checks" in item
                for item in result["limitations"]
            )
        )

        if success:

            print("\nFINAL LIVE INTEGRATION: SUCCESS")
            return 0

        print("\nFINAL LIVE INTEGRATION: FAILED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
