"""Verify dataset integration with the AI agent."""

import json

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.data_adapter import build_data_registry
from agent.data_demo import build_demo_repository
from agent.llm_service import LLMService
from agent.schemas import AgentRequest


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - DATA INTEGRATION")
    print("SYNTHETIC DATA ONLY")
    print("=" * 60)

    repository = build_demo_repository()

    registry = build_data_registry(
        repository
    )

    print("\nAVAILABLE DATASETS")

    print(json.dumps(
        repository.list_datasets(),
        indent=4,
    ))

    print("\nDIRECT DATA ADAPTER CHECK")

    summary = registry.execute(
        "get_dataset_summary",
        dataset_id="integration_demo",
        question="Show dataset summary.",
    )

    print(summary.model_dump_json(indent=4))

    assert summary.success
    assert summary.is_mock
    assert summary.data["total_records"] == 6

    print("\nDATA ADAPTER: SUCCESS")

    service = LLMService()

    if not service.is_configured:

        print("Gemini is not configured.")
        return 1

    agent = PurvarakshaAgent(
        config=AgentConfig(
            max_iterations=6,
            timeout_seconds=120,
        ),
        registry=registry,
        llm_service=service,
    )

    request = AgentRequest(
        question=(
            "Retrieve the dataset summary only. "
            "Report available bacteria, antibiotics "
            "and surveillance periods. "
            "Do not call other analytical tools."
        ),
        dataset_id="integration_demo",
    )

    result = agent.investigate(request)

    print("\nLIVE AGENT DATA INTEGRATION")

    print(result.model_dump_json(indent=4))

    if (
        result.status == "completed"
        and result.is_mock
        and any(
            evidence.source == "get_dataset_summary"
            and evidence.values.get(
                "total_records"
            ) == 6
            for evidence in result.evidence
        )
    ):

        print("\nLIVE DATA INTEGRATION: SUCCESS")
        return 0

    print("\nLIVE DATA INTEGRATION: FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
