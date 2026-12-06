"""Controlled data engineering tools for AI agent integration."""

from copy import deepcopy
import json

from data_engineering.data_service import DataService


DATA_TOOLS_VERSION = "1.0.0"


_TOOL_DEFINITIONS = {
    "get_data_service_status": {
        "description": (
            "Get data engineering service capabilities "
            "and current usage restrictions."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    "list_amr_data_sources": {
        "description": (
            "List cataloged AMR data sources and "
            "their validation and authorization status."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    "get_amr_data_source": {
        "description": (
            "Retrieve metadata and restrictions for "
            "a cataloged AMR data source."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "string",
                    "enum": [
                        "who_glass",
                        "icmr_amrsn",
                        "ncdc_nars_net",
                        "bvbrc",
                        "synthetic_demo",
                        "user_upload",
                    ],
                },
            },
            "required": ["source_id"],
            "additionalProperties": False,
        },
    },
    "get_synthetic_data_quality": {
        "description": (
            "Get the structural quality assessment "
            "of fictional demonstration data."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    "get_synthetic_data_provenance": {
        "description": (
            "Get provenance and integrity information "
            "for fictional demonstration data."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    "get_synthetic_dataset_summary": {
        "description": (
            "Get a summary of the internally generated "
            "fictional AMR demonstration dataset."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
}


def list_data_tool_definitions():
    """Return independent tool definitions."""

    return [
        {
            "name": name,
            **deepcopy(definition),
        }
        for name, definition in _TOOL_DEFINITIONS.items()
    ]


def _response(
    tool_name,
    *,
    success,
    data=None,
    error=None,
    is_mock=False,
):
    result = {
        "tool_name": tool_name,
        "success": success,
        "data": data,
        "error": error,
        "is_mock": is_mock,
    }

    json.dumps(result, allow_nan=False)

    return result


def _error(tool_name, code, message):
    return _response(
        tool_name,
        success=False,
        error={
            "code": code,
            "message": message,
        },
    )


class DataTools:
    """Read-only tools for controlled agent access."""

    def __init__(self):
        self._service = DataService()

    def list_tools(self):
        return list_data_tool_definitions()

    def execute(self, tool_name, arguments=None):

        if not isinstance(tool_name, str):
            return _error(
                "unknown",
                "INVALID_TOOL_NAME",
                "Tool name must be text.",
            )

        if tool_name not in _TOOL_DEFINITIONS:
            return _error(
                "unknown",
                "UNKNOWN_TOOL",
                "Requested data tool is unavailable.",
            )

        if arguments is None:
            arguments = {}

        if not isinstance(arguments, dict):
            return _error(
                tool_name,
                "INVALID_ARGUMENTS",
                "Tool arguments must be an object.",
            )

        if tool_name == "get_amr_data_source":

            if set(arguments) != {"source_id"}:
                return _error(
                    tool_name,
                    "INVALID_ARGUMENTS",
                    "Exactly one source_id is required.",
                )

            source_id = arguments["source_id"]

            allowed = (
                _TOOL_DEFINITIONS[tool_name]
                ["parameters"]["properties"]
                ["source_id"]["enum"]
            )

            if (
                not isinstance(source_id, str)
                or source_id not in allowed
            ):
                return _error(
                    tool_name,
                    "INVALID_SOURCE",
                    "Unknown or invalid data source.",
                )

        elif arguments:
            return _error(
                tool_name,
                "INVALID_ARGUMENTS",
                "This tool accepts no arguments.",
            )

        try:

            if tool_name == "get_data_service_status":
                data = self._service.get_service_status()

            elif tool_name == "list_amr_data_sources":
                data = {
                    "sources": (
                        self._service.list_data_sources()
                    ),
                }

            elif tool_name == "get_amr_data_source":
                data = self._service.get_data_source(
                    arguments["source_id"]
                )

            else:
                demo = self._service.get_synthetic_demo()

                if tool_name == "get_synthetic_data_quality":
                    data = demo["quality_report"]

                elif tool_name == "get_synthetic_data_provenance":
                    data = demo["provenance"]

                elif tool_name == "get_synthetic_dataset_summary":

                    payload = demo["payload"]
                    manifest = demo["manifest"]

                    data = {
                        "dataset_id": payload["dataset_id"],
                        "name": payload["name"],
                        "synthetic": True,
                        "total_records": (
                            manifest["record_count"]
                        ),
                        "dataset_context": (
                            manifest["dataset_context"]
                        ),
                        "payload_integrity_verified": (
                            demo["payload_integrity_verified"]
                        ),
                        "quality_status": (
                            demo["quality_report"]
                            ["quality_status"]
                        ),
                        "raw_records_included": False,
                        "repository_ingestion_performed": False,
                        "repository_ingestion_approved": False,
                        "analytics_approved": False,
                        "production_approved": False,
                        "individual_patient_prediction_eligible": False,
                        "limitations": [
                            "Fictional demonstration data only.",
                            "Not evidence of real AMR.",
                            "Not intended for clinical decisions.",
                        ],
                    }

                else:
                    return _error(
                        tool_name,
                        "UNKNOWN_TOOL",
                        "Requested data tool is unavailable.",
                    )

            return _response(
                tool_name,
                success=True,
                data=data,
                is_mock=tool_name.startswith("get_synthetic_"),
            )

        except Exception:
            # Internal exceptions are not exposed to the agent.
            return _error(
                tool_name,
                "DATA_TOOL_EXECUTION_FAILED",
                "The data tool could not complete its operation.",
            )