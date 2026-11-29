"""Identify the analytical intent of an AMR question."""

import re


INTENT_KEYWORDS = {
    "early_warning": [
        "alert", "alerts", "early warning", "warning",
        "warnings", "outbreak",
    ],
    "risk_assessment": [
        "risk", "critical", "severity", "danger",
        "concerning", "high priority",
    ],
    "anomaly_detection": [
        "anomaly", "anomalies", "unusual",
        "spike", "spikes", "sudden", "abnormal",
    ],
    "forecasting": [
        "forecast", "predict", "prediction",
        "future", "next month", "next year",
    ],
    "trend_analysis": [
        "trend", "trends", "increase", "increasing",
        "decrease", "decreasing", "over time",
        "monthly", "change", "changes",
    ],
    "resistance_analysis": [
        "resistance", "resistant", "susceptibility",
        "susceptible", "percentage", "antibiogram",
    ],
    "dataset_summary": [
        "dataset", "summary", "records",
        "samples", "overview", "data quality",
    ],
}


def identify_intents(question: str) -> list[str]:
    """Return all supported analytical intents."""

    normalized = question.lower().strip()
    intents = []

    for intent, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, normalized):
                intents.append(intent)
                break

    return intents or ["general_question"]


def identify_intent(question: str) -> str:
    """Return the highest-priority matched intent."""

    return identify_intents(question)[0]
