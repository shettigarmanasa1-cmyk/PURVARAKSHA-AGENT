"""Registry for available AMR analytical tools."""

from dataclasses import dataclass
from typing import Callable

from agent.schemas import ToolResult


@dataclass
class ToolDefinition:
    name: str
    description: str
    handler: Callable[..., ToolResult]


class ToolRegistry:

    def __init__(self):
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if not tool.name.strip():
            raise ValueError("Tool name cannot be empty.")

        if tool.name in self._tools:
            raise ValueError(
                f"Tool already registered: {tool.name}"
            )

        if not callable(tool.handler):
            raise TypeError("Tool handler must be callable.")

        self._tools[tool.name] = tool

    def list_tools(self) -> list[dict]:
        return [
            {
                "name": tool.name,
                "description": tool.description,
            }
            for tool in self._tools.values()
        ]

    def execute(self, name: str, **arguments) -> ToolResult:
        if name not in self._tools:
            return ToolResult(
                tool_name=name,
                success=False,
                error="Unknown analytical tool.",
            )

        try:
            result = self._tools[name].handler(**arguments)

            if not isinstance(result, ToolResult):
                raise TypeError("Invalid tool response.")

            if result.tool_name != name:
                raise ValueError("Tool response name mismatch.")

            return result

        except Exception:
            return ToolResult(
                tool_name=name,
                success=False,
                error="Analytical tool execution failed.",
            )


def build_default_registry() -> ToolRegistry:
    """Register placeholders for future analytical integrations."""

    registry = ToolRegistry()

    definitions = {
        "get_dataset_summary":
            "Retrieve validated AMR dataset information.",

        "calculate_resistance":
            "Calculate bacterial and antibiotic resistance statistics.",

        "analyze_trends":
            "Investigate changes in resistance over time.",

        "detect_anomalies":
            "Identify unusual resistance patterns.",

        "forecast_resistance":
            "Estimate future resistance trends.",

        "assess_risk":
            "Assess surveillance risk using analytical evidence.",

        "get_early_warnings":
            "Retrieve explainable early-warning alerts.",
    }

    def make_placeholder(tool_name):
        def handler(**kwargs):
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error="Analytical module is not connected yet.",
                is_mock=True,
            )

        return handler

    for name, description in definitions.items():
        registry.register(
            ToolDefinition(
                name=name,
                description=description,
                handler=make_placeholder(name),
            )
        )

    return registry
