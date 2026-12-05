"""Route natural-language AMR questions."""

import re

from agent.intent import identify_intents
from agent.member1_request_guard import is_supported_discovery_request


GENERAL_PATTERNS = [
    r"^what is (amr|antimicrobial resistance|antibiotic resistance)\??$",
    r"^what does amr mean\??$",
    r"^define (amr|antimicrobial resistance|antibiotic resistance)\??$",
    r"^explain (amr|antimicrobial resistance|antibiotic resistance)\??$",
    r"^what causes (amr|antimicrobial resistance|antibiotic resistance)\??$",
    r"^why is (amr|antimicrobial resistance) important\??$",
    r"^what is (an antibiogram|ast|clsi|eucast)\??$",
    r"^how does antimicrobial resistance develop\??$",
]


MEDICAL_PATTERNS = [
    r"\bwhich antibiotic should\b",
    r"\bwhat antibiotic should\b",
    r"\bwhat medicine should\b",
    r"\bprescribe\b",
    r"\bmy symptoms\b",
    r"\bdiagnose me\b",
    r"\bwhat dose\b",
    r"\bshould i take\b",
    r"\bhow much antibiotic\b",
]


DATA_PATTERNS = [
    r"\bmy dataset\b",
    r"\bthis dataset\b",
    r"\buploaded data\b",
    r"\bthese records\b",
    r"\bour data\b",
    r"\bthis report\b",
    r"\bwhich bacteria\b",
    r"\bwhich antibiotic\b",
    r"\bhighest resistance\b",
    r"\blowest resistance\b",
    r"\bhow many samples\b",
    r"\bhow many records\b",
    r"\bcompare\b",
    r"\be\.?\s*coli\b",
    r"\bk\.?\s*pneumoniae\b",
    r"\bescherichia coli\b",
    r"\bklebsiella pneumoniae\b",
]
DISCOVERY_PATTERNS = [
    r"^(?:what|which|list|show|available).*\bamr data sources?\b",
    r"^(?:show|describe|get|tell me about).*\bwho glass\b",
    r"^(?:show|describe|get|tell me about).*\bicmr amrsn\b",
    r"^(?:show|describe|get|tell me about).*\bncdc nars.net\b",
    r"^(?:show|describe|get|tell me about).*\bbv.brc\b",
    r"\bdata service status\b",
    r"\bsynthetic (?:data|dataset) (?:quality|provenance|summary)\b",
    r"\bquality of the synthetic dataset\b",
    r"\bprovenance of the synthetic dataset\b",
    r"\bsummary of the synthetic dataset\b",
    r"\bsynthetic dataset.*\bapproved\b",
]

def classify_question(question: str) -> str:

    normalized = " ".join(
        question.casefold().split()
    )

    if any(
        re.search(pattern, normalized)
        for pattern in MEDICAL_PATTERNS
    ):

       return "medical_request"
    if is_supported_discovery_request(question):
        return "data_discovery"

    if any(
        re.search(pattern, normalized)
        for pattern in DISCOVERY_PATTERNS
    ):
        return "data_discovery"

    if normalized.rstrip("!.?") in {
        "hello", "hi", "hey",
        "good morning", "good evening",
    }:

        return "greeting"

    if any(
        re.search(pattern, normalized)
        for pattern in GENERAL_PATTERNS
    ):

        return "general_amr"

    if any(
        re.search(pattern, normalized)
        for pattern in DATA_PATTERNS
    ):

        return "dataset_question"

    intents = identify_intents(question)

    if any(
        intent != "general_question"
        for intent in intents
    ):

        return "dataset_question"

    if re.search(
        r"\b(amr|antimicrobial|antibiotic|bacteria|"
        r"antibiotics|surveillance|microbes|ast)\b",
        normalized,
    ):

        return "general_amr"

    return "unclear_question"
