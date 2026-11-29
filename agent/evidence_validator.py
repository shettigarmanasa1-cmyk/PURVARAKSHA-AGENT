"""Final structural and numerical evidence validation."""

import json
import math

from agent.intent import identify_intents
from agent.schemas import AgentRequest, AgentResponse


REQUIRED_TOOLS = {
    "dataset_summary": "get_dataset_summary",
    "resistance_analysis": "calculate_resistance",
    "trend_analysis": "analyze_trends",
    "anomaly_detection": "detect_anomalies",
    "forecasting": "forecast_resistance",
    "risk_assessment": "assess_risk",
    "early_warning": "get_early_warnings",
}


def is_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def validate_resistance(data):

    rows = data.get("results")

    if not isinstance(rows, list) or not rows:

        return False

    for row in rows:

        if not isinstance(row, dict):

            return False

        tested = row.get("tested_count")
        resistant = row.get("resistant_count")
        percentage = row.get("resistance_percentage")

        if (
            type(tested) is not int
            or type(resistant) is not int
            or tested <= 0
            or resistant < 0
            or resistant > tested
            or not is_number(percentage)
        ):

            return False

        expected = resistant / tested * 100

        if not math.isclose(
            percentage,
            expected,
            rel_tol=0,
            abs_tol=0.0001,
        ):

            return False

        if not 0 <= percentage <= 100:

            return False

        if not row.get("bacteria") or not row.get("antibiotic"):

            return False

    return True


def validate_trends(data):

    rows = data.get("results")

    if not isinstance(rows, list) or not rows:

        return False

    for row in rows:

        if not isinstance(row, dict):

            return False

        if row.get("status") == "insufficient_data":

            if not row.get("reason"):

                return False

            continue

        first = row.get(
            "first_resistance_percentage"
        )

        latest = row.get(
            "latest_resistance_percentage"
        )

        change = row.get(
            "change_percentage_points"
        )

        if not all(
            is_number(value)
            for value in (first, latest, change)
        ):

            return False

        if not (
            0 <= first <= 100
            and 0 <= latest <= 100
        ):

            return False

        if not math.isclose(
            latest - first,
            change,
            rel_tol=0,
            abs_tol=0.0002,
        ):

            return False

        expected_direction = (
            "increasing" if change > 0
            else "decreasing" if change < 0
            else "stable"
        )

        if row.get("direction") != expected_direction:

            return False

    return True


def validate_evidence(
    request: AgentRequest,
    result: AgentResponse,
) -> list[str]:

    errors = []

    if result.dataset_id != request.dataset_id:

        errors.append("Response dataset ID mismatch.")

    if not result.evidence:

        errors.append("No analytical evidence collected.")

        return errors

    sources = set()

    risk_values = []

    for evidence in result.evidence:

        sources.add(evidence.source)

        data = evidence.values

        if evidence.dataset_id != request.dataset_id:

            errors.append("Evidence dataset ID mismatch.")

        if evidence.source not in result.tools_used:

            errors.append("Evidence has no matching executed tool.")

        if not data:

            errors.append("Empty analytical evidence.")

            continue

        if (
            "dataset_id" in data
            and data["dataset_id"] != request.dataset_id
        ):

            errors.append("Analytical payload dataset ID mismatch.")

        try:

            json.dumps(data, allow_nan=False)

        except (
            TypeError,
            ValueError,
            RecursionError,
        ):

            errors.append("Evidence is not valid JSON.")

        if (
            data.get("synthetic") is True
            and not result.is_mock
        ):

            errors.append("Synthetic provenance mismatch.")

        if evidence.source == "calculate_resistance":

            if not validate_resistance(data):

                errors.append("Invalid resistance calculation.")

        elif evidence.source == "analyze_trends":

            if not validate_trends(data):

                errors.append("Invalid trend calculation.")

        elif evidence.source == "assess_risk":

            level = data.get("risk_level")

            risk_values.append(level)

            if level != "Unassessed":

                reasons = data.get("reasons")
                method = data.get("method")

                if (
                    not isinstance(reasons, list)
                    or not reasons
                    or not all(
                        isinstance(reason, str)
                        and reason.strip()
                        for reason in reasons
                    )
                    or not isinstance(method, str)
                    or not method.strip()
                ):

                    errors.append(
                        "Risk classification lacks supporting evidence."
                    )

    if "get_dataset_summary" not in sources:

        errors.append("Dataset summary evidence is missing.")

    intents = identify_intents(
        request.question
    )

    for intent in intents:

        required = REQUIRED_TOOLS.get(intent)

        if required and required not in sources:

            errors.append(
                f"Required analytical evidence missing: {required}."
            )

    if result.risk_level != "Unassessed":

        if (
            not risk_values
            or any(
                level != result.risk_level
                for level in risk_values
            )
        ):

            errors.append("Risk classification mismatch.")

    elif any(
        level != "Unassessed"
        for level in risk_values
    ):

        errors.append("Conflicting risk evidence.")

    return list(dict.fromkeys(errors))
