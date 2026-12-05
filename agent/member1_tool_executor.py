"""Secure execution of Member 1 data tools."""

import json

from agent.member1_adapter import Member1Adapter
from agent.member1_tool_definitions import SOURCE_IDS
from agent.schemas import ToolResult


class Member1ToolExecutor:

    def __init__(self, adapter=None):
        self.adapter = adapter if adapter is not None else Member1Adapter()
        self.allowed_tools = {
            tool["name"] for tool in self.adapter.list_tools()
        }

    def execute(self, call):
        function = call.get("function", {}) if isinstance(call, dict) else {}

        if not isinstance(function, dict):
            function = {}

        name = function.get("name", "unknown")

        if not isinstance(name, str) or not name.strip():
            name = "unknown"

        def reject(message):
            return ToolResult(
                tool_name=name,
                success=False,
                error=message,
            )

        if name not in self.allowed_tools:
            return reject("Data tool is not registered.")

        raw = function.get("arguments", "{}")

        if not isinstance(raw, str) or len(raw) > 10000:
            return reject("Invalid argument format or size.")

        try:
            arguments = json.loads(raw)
        except (ValueError, RecursionError):
            return reject("Invalid JSON arguments.")

        if not isinstance(arguments, dict):
            return reject("Arguments must be an object.")

        if name == "get_amr_data_source":
            if set(arguments) != {"source_id"}:
                return reject("Only source_id is permitted.")

            source_id = arguments["source_id"]

            if not isinstance(source_id, str) or source_id not in SOURCE_IDS:
                return reject("Invalid AMR source ID.")

        elif arguments:
            return reject("This tool accepts no arguments.")

        result = self.adapter.execute(name, arguments)

        if result.success:
            if not result.data:
                return reject("Tool returned no evidence.")

            try:
                serialized = json.dumps(result.data, allow_nan=False)
            except (TypeError, ValueError, RecursionError):
                return reject("Invalid tool evidence.")

            if len(serialized) > 100000:
                return reject("Tool evidence exceeds size limit.")

            if name.startswith("get_synthetic_") and not result.is_mock:
                return reject("Missing synthetic data label.")

        return result
