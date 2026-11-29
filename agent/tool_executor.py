"""Validate and execute AI-requested tools."""

import json

from agent.schemas import ToolResult
from agent.tool_registry import ToolRegistry


class ToolExecutor:

    def __init__(self, registry: ToolRegistry):

        self.registry = registry

    def execute(
        self,
        call: dict,
        allowed_dataset_id: str | None,
        original_question: str,
    ) -> ToolResult:

        function = call.get("function", {})

        if not isinstance(function, dict):
            function = {}

        name = function.get("name", "unknown")

        if not isinstance(name, str):
            name = "unknown"

        def reject(message):

            return ToolResult(
                tool_name=name,
                success=False,
                error=message,
            )

        allowed_tools = {
            tool["name"]
            for tool in self.registry.list_tools()
        }

        if name not in allowed_tools:
            return reject("Tool is not registered.")

        if not allowed_dataset_id:
            return reject("No dataset was selected.")

        raw_arguments = function.get(
            "arguments", "{}"
        )

        if not isinstance(raw_arguments, str):
            return reject("Invalid argument format.")

        if len(raw_arguments) > 10000:
            return reject("Tool arguments are too large.")

        try:
            arguments = json.loads(raw_arguments)

        except (ValueError, RecursionError):
            return reject("Invalid JSON arguments.")

        if not isinstance(arguments, dict):
            return reject("Arguments must be an object.")

        allowed_fields = {
            "dataset_id",
            "question",
        }

        if set(arguments) - allowed_fields:
            return reject("Unsupported tool arguments.")

        dataset_id = arguments.get("dataset_id")

        if dataset_id != allowed_dataset_id:
            return reject("Dataset access denied.")

        question = arguments.get(
            "question",
            original_question,
        )

        if not isinstance(question, str):
            return reject("Invalid question argument.")

        if not question.strip() or len(question) > 4000:
            return reject("Invalid question length.")

        result = self.registry.execute(
            name,
            dataset_id=allowed_dataset_id,
            question=question,
        )

        if result.success:

            if not result.data:
                return reject("Tool returned no evidence.")

            try:

                serialized = json.dumps(
                    result.data,
                    allow_nan=False,
                )

            except (TypeError, ValueError, RecursionError):

                return reject(
                    "Tool returned invalid evidence."
                )

            if len(serialized) > 100000:

                return reject(
                    "Tool result exceeds the size limit."
                )

        return result
