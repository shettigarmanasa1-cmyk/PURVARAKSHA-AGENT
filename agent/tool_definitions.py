"""Expose registered analytical tools to Gemini."""

from agent.tool_registry import ToolRegistry


def build_tool_definitions(
    registry: ToolRegistry,
) -> list[dict]:

    definitions = []

    for tool in registry.list_tools():

        definitions.append({
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dataset_id": {
                            "type": "string",
                            "description": (
                                "Use the dataset ID supplied "
                                "by the application."
                            ),
                        },
                        "question": {
                            "type": "string",
                            "description": (
                                "The analytical question "
                                "to investigate."
                            ),
                        },
                    },
                    "required": ["dataset_id"],
                    "additionalProperties": False,
                },
            },
        })

    return definitions
