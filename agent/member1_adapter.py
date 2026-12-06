
"""Connect Member 1's controlled data tools to the AI agent."""

from data_engineering.data_tools import DataTools
from agent.schemas import ToolResult


class Member1Adapter:
    """Convert data engineering responses into agent tool results."""

    def __init__(self):
        self.data_tools = DataTools()

    def list_tools(self) -> list[dict]:
        return self.data_tools.list_tools()

    def execute(
        self,
        tool_name: str,
        arguments: dict | None = None,
    ) -> ToolResult:

        try:
            result = self.data_tools.execute(
                tool_name,
                arguments,
            )

            if not result["success"]:
                error = result.get("error") or {}

                return ToolResult(
                    tool_name=tool_name,
                    success=False,
                    error=error.get(
                        "message",
                        "Data tool execution failed.",
                    ),
                    is_mock=result.get("is_mock", False),
                )

            return ToolResult(
                tool_name=tool_name,
                success=True,
                data=result["data"],
                is_mock=result.get("is_mock", False),
            )

        except Exception:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error="Data engineering integration failed.",
            )

def register_member1_tools(registry, adapter=None):
    """Register controlled data engineering tools."""

    from agent.tool_registry import ToolDefinition

    if adapter is None:
        adapter = Member1Adapter()

    definitions = adapter.list_tools()

    existing_names = {
        tool["name"]
        for tool in registry.list_tools()
    }

    new_names = {
        tool["name"]
        for tool in definitions
    }

    if existing_names.intersection(new_names):
        raise ValueError(
            "Member 1 tools are already registered."
        )

    def make_handler(tool_name):

        def handler(**arguments):
            return adapter.execute(
                tool_name,
                arguments,
            )

        return handler

    for tool in definitions:

        registry.register(
            ToolDefinition(
                name=tool["name"],
                description=tool["description"],
                handler=make_handler(tool["name"]),
            )
        )

    return registry
