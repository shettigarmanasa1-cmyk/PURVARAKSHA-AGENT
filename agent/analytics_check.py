"""Test Gemini with calculated analytical evidence."""

from agent.analytics_adapter import (
    build_analytics_registry,
)

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.data_demo import build_demo_repository
from agent.llm_service import LLMService

from agent.reference_analytics import (
    build_reference_handlers,
)

from agent.schemas import AgentRequest


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - ANALYTICAL INTEGRATION")
    print("SYNTHETIC DATA ONLY")
    print("=" * 60)

    repository = build_demo_repository()

    registry = build_analytics_registry(
        repository=repository,
        handlers=build_reference_handlers(),
    )

    resistance = registry.execute(
        "calculate_resistance",
        dataset_id="integration_demo",
    )

    trends = registry.execute(
        "analyze_trends",
        dataset_id="integration_demo",
    )

    assert resistance.success
    assert trends.success

    assert resistance.data["result_count"] == 6
    assert trends.data["result_count"] == 2

    print("\nRESISTANCE CALCULATION")

    print(
        resistance.model_dump_json(indent=4)
    )

    print("\nTREND ANALYSIS")

    print(
        trends.model_dump_json(indent=4)
    )

    print("\nREFERENCE ANALYTICS: SUCCESS")

    service = LLMService()

    if not service.is_configured:

        print("Gemini is not configured.")
        return 1

    agent = PurvarakshaAgent(
        config=AgentConfig(
            max_iterations=8,
            max_tool_calls=8,
            timeout_seconds=120,
        ),
        registry=registry,
        llm_service=service,
    )

    result = agent.investigate(
        AgentRequest(
            question=(
                "Retrieve the dataset summary first. "
                "Then call calculate_resistance and "
                "analyze_trends. Examine the calculated "
                "results and finish the investigation. "
                "Do not request unavailable tools."
            ),
            dataset_id="integration_demo",
        )
    )

    print("\nLIVE ANALYTICAL INVESTIGATION")

    print(
        result.model_dump_json(indent=4)
    )

    sources = {
        item.source
        for item in result.evidence
    }

    required = {
        "get_dataset_summary",
        "calculate_resistance",
        "analyze_trends",
    }

    if (
        result.status == "completed"
        and result.is_mock
        and required.issubset(sources)
        and result.risk_level == "Unassessed"
    ):

        print("\nLIVE ANALYTICAL INTEGRATION: SUCCESS")
        return 0

    print("\nLIVE ANALYTICAL INTEGRATION: FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
