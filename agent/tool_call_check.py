"""Test actual Gemini function calling with synthetic data."""

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.llm_service import LLMService
from agent.mock_tools import build_mock_registry
from agent.schemas import AgentRequest


def main():

    print("=" * 60)
    print("PURVARAKSHA AGENT - LIVE TOOL CALLING")
    print("SYNTHETIC DATA ONLY")
    print("=" * 60)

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
        registry=build_mock_registry(),
        llm_service=service,
    )

    request = AgentRequest(
        question=(
            "Retrieve the dataset summary first. "
            "Then calculate E. coli resistance "
            "to Ciprofloxacin. Use the returned "
            "evidence and finish the investigation."
        ),
        dataset_id="demo_dataset",
    )

    result = agent.investigate(request)

    print(result.model_dump_json(indent=4))

    sources = {
        item.source for item in result.evidence
    }

    required = {
        "get_dataset_summary",
        "calculate_resistance",
    }

    if (
        result.status == "completed"
        and result.is_mock
        and required.issubset(sources)
    ):

        print("\nLIVE TOOL CALLING: SUCCESS")
        return 0

    print("\nLIVE TOOL CALLING: FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
