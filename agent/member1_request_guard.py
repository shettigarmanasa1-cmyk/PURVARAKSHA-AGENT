"""Conservative request guard for read-only data discovery."""

import re


SOURCE = (
    r"(?:who[\s_-]+glass|"
    r"icmr[\s_-]+amrsn|"
    r"ncdc[\s_-]+nars[.\s_-]+net|"
    r"bv[.\s_-]?brc|"
    r"synthetic[\s_-]+demo|"
    r"user[\s_-]+upload)"
)

METADATA = r"(?:quality|provenance|summary)"

SUPPORTED_PATTERNS = [
    r"(?:what is the |show |get )?data service status",

    r"(?:list|show|get) (?:the )?(?:available )?amr data sources",

    r"(?:what|which) amr data sources are available",

    rf"(?:show|describe|get|tell me about) {SOURCE}",

    rf"(?:show|get|describe) (?:the )?synthetic "
    rf"(?:data|dataset) {METADATA}"
    rf"(?: and {METADATA})?",

    rf"(?:show|get|describe|what is) (?:the )?"
    rf"{METADATA} of the synthetic dataset",

    r"is the synthetic dataset approved"
    r"(?: for (?:analytics|ingestion|production))?",
]


def is_supported_discovery_request(question):

    if not isinstance(question, str):
        return False

    normalized = " ".join(question.casefold().split())

    normalized = normalized.rstrip("?.!")

    return any(
        re.fullmatch(pattern, normalized)
        for pattern in SUPPORTED_PATTERNS
    )
