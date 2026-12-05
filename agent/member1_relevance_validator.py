"""Independent relevance checks for AMR discovery tool calls."""

import json
import re
from collections import Counter


SOURCE_PATTERNS = {
    "who_glass": r"\bwho[\s_-]+glass\b",
    "icmr_amrsn": r"\bicmr[\s_-]+amrsn\b",
    "ncdc_nars_net": r"\bncdc[\s_-]+nars[.\s_-]+net\b",
    "bvbrc": r"\bbv[.\s_-]?brc\b",
    "synthetic_demo": r"\bsynthetic[\s_-]+demo\b",
    "user_upload": r"\buser[\s_-]+upload\b",
}


def expected_discovery_calls(question):
    normalized = " ".join(question.casefold().split())

    expected = []

    if re.search(r"\bamr data sources?\b", normalized):
        expected.append(("list_amr_data_sources", None))

    if re.search(r"\bdata service status\b", normalized):
        expected.append(("get_data_service_status", None))

    for source_id, pattern in SOURCE_PATTERNS.items():
        if re.search(pattern, normalized):
            expected.append(("get_amr_data_source", source_id))

    if re.search(r"\bsynthetic\b", normalized):

        if re.search(r"\bquality\b", normalized):
            expected.append(
                ("get_synthetic_data_quality", None)
            )

        if re.search(r"\bprovenance\b", normalized):
            expected.append(
                ("get_synthetic_data_provenance", None)
            )

        if re.search(
            r"\b(summary|approved|approval)\b",
            normalized,
        ):
            expected.append(
                ("get_synthetic_dataset_summary", None)
            )

    return expected


def validate_discovery_calls(question, calls):

    expected = expected_discovery_calls(question)

    if not expected:
        return ["Unsupported discovery request."]

    if not isinstance(calls, list) or not 1 <= len(calls) <= 6:
        return ["Invalid discovery tool call count."]

    actual = []

    for call in calls:

        if not isinstance(call, dict):
            return ["Invalid discovery tool call."]

        function = call.get("function")

        if not isinstance(function, dict):
            return ["Invalid discovery function."]

        name = function.get("name")
        raw = function.get("arguments", "{}")

        if not isinstance(name, str):
            return ["Invalid discovery tool name."]

        if not isinstance(raw, str) or len(raw) > 10000:
            return ["Invalid discovery arguments."]

        try:
            arguments = json.loads(raw)
        except (ValueError, RecursionError):
            return ["Invalid discovery JSON."]

        if not isinstance(arguments, dict):
            return ["Invalid discovery argument object."]

        if name == "get_amr_data_source":

            if set(arguments) != {"source_id"}:
                return ["Invalid source arguments."]

            source_id = arguments["source_id"]

            if not isinstance(source_id, str):
                return ["Invalid source ID."]

        else:

            if arguments:
                return ["Unexpected discovery arguments."]

            source_id = None

        actual.append((name, source_id))

    if len(actual) != len(set(actual)):
        return ["Duplicate discovery tool calls."]

    if Counter(actual) != Counter(expected):
        return [
            "Discovery tools do not match the supported request."
        ]

    return []
