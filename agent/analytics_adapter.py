"""Connect validated datasets to analytical handlers."""

import json

from agent.analytics_contract import (
    ANALYTICAL_TOOLS,
    AnalyticsHandler,
    AnalyticsUnavailableError,
)

from agent.data_adapter import DataAdapter

from agent.data_repository import (
    DatasetRepository,
    DatasetNotFoundError,
)

from agent.schemas import ToolResult

from agent.tool_registry import (
    ToolDefinition,
    ToolRegistry,
)


class AnalyticsAdapter:

    def __init__(
        self,
        repository: DatasetRepository,
        handlers: dict[str, AnalyticsHandler] | None = None,
    ):

        self.repository = repository
        self.handlers = dict(handlers or {})

        for name, handler in self.handlers.items():

            if name not in ANALYTICAL_TOOLS:

                raise ValueError(
                    f"Unsupported analytical tool: {name}"
                )

            if not callable(handler):

                raise TypeError(
                    "Analytical handler must be callable."
                )

    def execute(
        self,
        tool_name: str,
        dataset_id: str,
        question: str = "",
    ) -> ToolResult:

        def reject(message, synthetic=False):

            return ToolResult(
                tool_name=tool_name,
                success=False,
                error=message,
                is_mock=synthetic,
            )

        if tool_name not in ANALYTICAL_TOOLS:

            return reject(
                "Unsupported analytical tool."
            )

        try:

            dataset = self.repository.get(
                dataset_id
            )

        except DatasetNotFoundError:

            return reject(
                "Selected dataset was not found."
            )

        handler = self.handlers.get(tool_name)

        if handler is None:

            return reject(
                "Analytical module is not connected yet.",
                dataset.is_synthetic,
            )

        try:

            data = handler(
                dataset=dataset,
                question=question,
            )

        except AnalyticsUnavailableError:

            return reject(
                "Requested analytical result is unavailable.",
                dataset.is_synthetic,
            )

        except Exception:

            return reject(
                "Analytical execution failed.",
                dataset.is_synthetic,
            )

        if not isinstance(data, dict) or not data:

            return reject(
                "Analytical module returned no evidence.",
                dataset.is_synthetic,
            )

        try:

            serialized = json.dumps(
                data,
                allow_nan=False,
            )

        except (
            TypeError,
            ValueError,
            RecursionError,
        ):

            return reject(
                "Invalid analytical evidence.",
                dataset.is_synthetic,
            )

        if len(serialized) > 90000:

            return reject(
                "Analytical evidence exceeds the size limit.",
                dataset.is_synthetic,
            )

        if tool_name == "assess_risk":

            level = data.get("risk_level")

            if not isinstance(level, str) or level not in {
                "Low",
                "Medium",
                "High",
                "Critical",
                "Unassessed",
            }:

                return reject(
                    "Invalid risk classification.",
                    dataset.is_synthetic,
                )

            if level != "Unassessed":

                reasons = data.get("reasons")

                if (
                    not isinstance(reasons, list)
                    or not reasons
                    or not all(
                        isinstance(reason, str)
                        and reason.strip()
                        for reason in reasons
                    )
                    or not isinstance(
                        data.get("method"), str
                    )
                    or not data["method"].strip()
                ):

                    return reject(
                        "Risk classification requires supporting evidence.",
                        dataset.is_synthetic,
                    )

        return ToolResult(
            tool_name=tool_name,
            success=True,
            is_mock=dataset.is_synthetic,
            data={
                **data,
                "dataset_id": dataset.dataset_id,
                "source": dataset.source,
                "synthetic": dataset.is_synthetic,
            },
        )


def build_analytics_registry(
    repository: DatasetRepository,
    handlers: dict[str, AnalyticsHandler] | None = None,
) -> ToolRegistry:

    registry = ToolRegistry()

    data_adapter = DataAdapter(
        repository
    )

    analytics_adapter = AnalyticsAdapter(
        repository,
        handlers,
    )

    registry.register(
        ToolDefinition(
            name="get_dataset_summary",
            description=(
                "Retrieve validated AMR dataset metadata "
                "before requesting analytical tools."
            ),
            handler=data_adapter.get_dataset_summary,
        )
    )

    def make_handler(tool_name):

        def handler(
            dataset_id: str,
            question: str = "",
        ):

            return analytics_adapter.execute(
                tool_name=tool_name,
                dataset_id=dataset_id,
                question=question,
            )

        return handler

    for name, description in ANALYTICAL_TOOLS.items():

        if name not in analytics_adapter.handlers:

            description += (
                " Currently unavailable; "
                "the analytical module is not connected."
            )

        registry.register(
            ToolDefinition(
                name=name,
                description=description,
                handler=make_handler(name),
            )
        )

    return registry
