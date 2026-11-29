"""Connect validated AMR datasets to agent tools."""

from agent.data_repository import (
    DatasetRepository,
    DatasetNotFoundError,
)

from agent.schemas import ToolResult

from agent.tool_registry import (
    ToolDefinition,
    ToolRegistry,
)


class DataAdapter:

    def __init__(
        self,
        repository: DatasetRepository,
    ):

        self.repository = repository

    def get_dataset_summary(
        self,
        dataset_id: str,
        question: str = "",
    ) -> ToolResult:

        tool_name = "get_dataset_summary"

        try:

            dataset = self.repository.get(
                dataset_id
            )

        except DatasetNotFoundError:

            return ToolResult(
                tool_name=tool_name,
                success=False,
                error="Selected dataset was not found.",
            )

        records = dataset.records

        periods = [
            record.period for record in records
        ]

        standards = sorted({
            record.ast_standard
            for record in records
        })

        limitations = []

        if "Unknown" in standards:

            limitations.append(
                "Some AST interpretation standards are unknown."
            )

        if len(standards) > 1:

            limitations.append(
                "Multiple AST standards are present. "
                "Comparability requires review."
            )

        if dataset.is_synthetic:

            limitations.append(
                "Synthetic demonstration data only."
            )

        return ToolResult(
            tool_name=tool_name,
            success=True,
            is_mock=dataset.is_synthetic,
            data={
                "dataset_id": dataset.dataset_id,
                "name": dataset.name,
                "source": dataset.source,
                "source_url": dataset.source_url,
                "synthetic": dataset.is_synthetic,
                "total_records": len(records),

                "bacteria": sorted({
                    record.bacteria
                    for record in records
                }),

                "antibiotics": sorted({
                    record.antibiotic
                    for record in records
                }),

                "locations": sorted({
                    record.location
                    for record in records
                }),

                "period_start": min(
                    periods
                ).isoformat(),

                "period_end": max(
                    periods
                ).isoformat(),

                "ast_standards": standards,

                "validation_status": (
                    "structurally_validated"
                ),

                "limitations": limitations,
            },
        )


def build_data_registry(
    repository: DatasetRepository,
) -> ToolRegistry:

    registry = ToolRegistry()

    adapter = DataAdapter(repository)

    registry.register(
        ToolDefinition(
            name="get_dataset_summary",
            description=(
                "Retrieve validated AMR dataset metadata, "
                "available bacteria, antibiotics, locations "
                "and surveillance periods."
            ),
            handler=adapter.get_dataset_summary,
        )
    )

    pending_tools = {
        "calculate_resistance":
            "Calculate resistance percentages.",

        "analyze_trends":
            "Analyze resistance trends.",

        "detect_anomalies":
            "Detect unusual resistance patterns.",

        "forecast_resistance":
            "Forecast future resistance.",

        "assess_risk":
            "Assess surveillance risk.",

        "get_early_warnings":
            "Retrieve early warning alerts.",
    }

    def make_pending_handler(name):

        def handler(
            dataset_id: str,
            question: str = "",
        ):

            if not repository.exists(dataset_id):

                return ToolResult(
                    tool_name=name,
                    success=False,
                    error="Selected dataset was not found.",
                )

            return ToolResult(
                tool_name=name,
                success=False,
                error=(
                    "Analytical module is not connected yet."
                ),
            )

        return handler

    for name, description in pending_tools.items():

        registry.register(
            ToolDefinition(
                name=name,
                description=description,
                handler=make_pending_handler(name),
            )
        )

    return registry
