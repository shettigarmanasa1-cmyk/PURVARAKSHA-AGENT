"""Member 3 integration with the existing agent registry."""

from agent.analytics_adapter import build_analytics_registry
from ml_risk.handlers import build_ml_handlers


def build_integrated_registry(repository):
    return build_analytics_registry(
        repository=repository,
        handlers=build_ml_handlers(),
    )


def execute_analytics(
    repository,
    dataset_id,
    tool_name,
    question="",
):
    registry = build_integrated_registry(repository)

    return registry.execute(
        tool_name,
        dataset_id=dataset_id,
        question=question,
    )
