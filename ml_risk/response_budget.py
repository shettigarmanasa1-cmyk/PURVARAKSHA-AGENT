"""Keep analytical evidence within the agent response budget."""

import json

from agent.analytics_contract import AnalyticsUnavailableError


MAX_EVIDENCE_CHARACTERS = 80000


def serialized_size(value):
    return len(
        json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
        )
    )


def limit_response(result):
    result = dict(result)

    rows = list(result.get("results", []))
    original_returned = len(rows)

    if "results" not in result:
        if serialized_size(result) > MAX_EVIDENCE_CHARACTERS:
            raise AnalyticsUnavailableError(
                "Analytical evidence exceeds response budget."
            )

        return result

    has_alerts = "alerts" in result

    def update(count):
        result["results"] = rows[:count]

        if has_alerts:
            result["alerts"] = rows[:count]

        result["returned_count"] = count

        result["truncated"] = (
            result.get("result_count", original_returned)
            > count
        )

        result["response_budget"] = {
            "maximum_characters": MAX_EVIDENCE_CHARACTERS,
            "rows_before_budget": original_returned,
            "rows_after_budget": count,
            "budget_truncated": count < original_returned,
        }

    update(original_returned)

    if serialized_size(result) <= MAX_EVIDENCE_CHARACTERS:
        return result

    low = 0
    high = original_returned

    while low < high:
        middle = (low + high + 1) // 2
        update(middle)

        if serialized_size(result) <= MAX_EVIDENCE_CHARACTERS:
            low = middle
        else:
            high = middle - 1

    update(low)

    if serialized_size(result) > MAX_EVIDENCE_CHARACTERS:
        raise AnalyticsUnavailableError(
            "Analytical metadata exceeds response budget."
        )

    if original_returned and low == 0:
        raise AnalyticsUnavailableError(
            "No complete evidence row fits the response budget."
        )

    return result
