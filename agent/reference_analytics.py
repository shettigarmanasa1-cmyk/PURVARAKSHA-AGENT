"""Reference calculations for analytical integration.

These calculations support integration testing.
They do not replace Member 3's final analytical models.
"""

from collections import defaultdict

from agent.data_contract import AMRDataset


def group_key(record):

    return (
        record.bacteria,
        record.antibiotic,
        record.location,
        record.ast_standard,
    )


def percentage(resistant, tested):

    if tested <= 0:
        raise ValueError("Invalid denominator.")

    return round(
        resistant / tested * 100,
        4,
    )


def calculate_resistance(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    groups = defaultdict(
        lambda: {
            "tested_count": 0,
            "resistant_count": 0,
            "intermediate_count": 0,
            "susceptible_count": 0,
        }
    )

    for record in dataset.records:

        key = (
            record.period.isoformat(),
            *group_key(record),
        )

        counts = groups[key]

        counts["tested_count"] += record.tested_count

        counts["resistant_count"] += (
            record.resistant_count
        )

        counts["intermediate_count"] += (
            record.intermediate_count
        )

        counts["susceptible_count"] += (
            record.susceptible_count
        )

    results = []

    for key, counts in sorted(groups.items()):

        period, bacteria, antibiotic, location, standard = key

        results.append({
            "period": period,
            "bacteria": bacteria,
            "antibiotic": antibiotic,
            "location": location,
            "ast_standard": standard,
            **counts,
            "resistance_percentage": percentage(
                counts["resistant_count"],
                counts["tested_count"],
            ),
        })

    return {
        "method": "resistant_count / tested_count * 100",
        "result_count": len(results),
        "results": results,
        "limitations": [
            "Descriptive resistance percentages only.",
            "Intermediate outcomes are not counted as resistant.",
            "Results are separated by period, location and AST standard.",
            "No clinical interpretation is provided.",
        ],
    }


def analyze_trends(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    resistance = calculate_resistance(
        dataset,
        question,
    )

    groups = defaultdict(list)

    for row in resistance["results"]:

        key = (
            row["bacteria"],
            row["antibiotic"],
            row["location"],
            row["ast_standard"],
        )

        groups[key].append(row)

    results = []

    for key, rows in sorted(groups.items()):

        rows.sort(
            key=lambda row: row["period"]
        )

        bacteria, antibiotic, location, standard = key

        base = {
            "bacteria": bacteria,
            "antibiotic": antibiotic,
            "location": location,
            "ast_standard": standard,
            "period_count": len(rows),
        }

        if len(rows) < 2:

            results.append({
                **base,
                "status": "insufficient_data",
                "reason": (
                    "At least two surveillance periods "
                    "are required."
                ),
            })

            continue

        if standard == "Unknown":

            results.append({
                **base,
                "status": "insufficient_data",
                "reason": (
                    "AST standard is unknown. "
                    "Comparability requires review."
                ),
            })

            continue

        first = rows[0]
        latest = rows[-1]

        previous_rate = (
            first["resistant_count"]
            / first["tested_count"]
            * 100
        )

        latest_rate = (
            latest["resistant_count"]
            / latest["tested_count"]
            * 100
        )

        change = round(
            latest_rate - previous_rate,
            4,
        )

        if change > 0:

            direction = "increasing"

        elif change < 0:

            direction = "decreasing"

        else:

            direction = "stable"

        results.append({
            **base,
            "status": "descriptive_comparison",
            "first_period": first["period"],
            "latest_period": latest["period"],
            "first_resistance_percentage": round(
                previous_rate, 4
            ),
            "latest_resistance_percentage": round(
                latest_rate, 4
            ),
            "change_percentage_points": change,
            "direction": direction,
            "first_tested_count": first["tested_count"],
            "latest_tested_count": latest["tested_count"],
        })

    return {
        "method": "first-to-last observed period comparison",
        "result_count": len(results),
        "results": results,
        "limitations": [
            "Descriptive endpoint comparison only.",
            "This is not a statistical significance test.",
            "Intermediate periods may fluctuate.",
            "Changes do not establish an outbreak.",
            "Sampling and AST breakpoint changes require review.",
        ],
    }


def build_reference_handlers():

    return {
        "calculate_resistance": calculate_resistance,
        "analyze_trends": analyze_trends,
    }
