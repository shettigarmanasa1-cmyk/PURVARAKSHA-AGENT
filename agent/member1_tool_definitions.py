
"""Gemini function definitions for controlled data tools."""

from agent.member1_adapter import Member1Adapter


SOURCE_IDS = [
    "who_glass",
    "icmr_amrsn",
    "ncdc_nars_net",
    "bvbrc",
    "synthetic_demo",
    "user_upload",
]


def build_member1_tool_definitions():
    adapter = Member1Adapter()
    definitions = []

    for tool in adapter.list_tools():
        name = tool["name"]

        properties = {}
        required = []

        if name == "get_amr_data_source":
            properties["source_id"] = {
                "type": "string",
                "enum": SOURCE_IDS,
                "description": "Registered AMR data source ID.",
            }

            required.append("source_id")

        definitions.append({
            "type": "function",
            "function": {
                "name": name,
                "description": tool["description"],
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": False,
                },
            },
        })

    return definitions

