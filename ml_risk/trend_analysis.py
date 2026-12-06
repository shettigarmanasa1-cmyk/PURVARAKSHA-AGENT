"""Descriptive AMR surveillance trend analysis."""

from collections import defaultdict
from datetime import date
from statistics import linear_regression

from agent.data_contract import AMRDataset
from ml_risk.resistance import resistance_rows
from ml_risk.config import MIN_SAMPLE_SIZE, MAX_RESULT_ROWS


def trend_rows(dataset: AMRDataset):
    groups = defaultdict(list)

    for row in resistance_rows(dataset):
        key = (
            row["bacteria"].casefold(),
            row["antibiotic"].casefold(),
            row["location"].casefold(),
            row["ast_standard"],
        )
        groups[key].append(row)

    results = []

    for key, rows in sorted(groups.items()):
        rows.sort(key=lambda r: r["period"])

        first = rows[0]
        latest = rows[-1]

        base = {
            "bacteria": first["bacteria"],
            "antibiotic": first["antibiotic"],
            "location": first["location"],
            "ast_standard": first["ast_standard"],
            "period_count": len(rows),
        }

        if len(rows) < 2:
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": "At least two periods are required.",
            })
            continue

        if first["ast_standard"] not in {"CLSI", "EUCAST"}:
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": "AST standard comparability requires review.",
            })
            continue

        if any(
            r["tested_count"] < MIN_SAMPLE_SIZE
            for r in rows
        ):
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": "One or more periods have small samples.",
            })
            continue

        rates = [
            r["resistant_count"] / r["tested_count"] * 100
            for r in rows
        ]

        change = round(rates[-1] - rates[0], 4)

        start = date.fromisoformat(first["period"])

        elapsed_years = [
            (date.fromisoformat(r["period"]) - start).days
            / 365.25
            for r in rows
        ]

        slope = linear_regression(
            elapsed_years, rates
        ).slope

        direction = (
            "increasing" if change > 0
            else "decreasing" if change < 0
            else "stable"
        )

        consecutive_changes = [
            {
                "from_period": rows[i - 1]["period"],
                "to_period": rows[i]["period"],
                "change_percentage_points": round(
                    rates[i] - rates[i - 1], 4
                ),
            }
            for i in range(1, len(rows))
        ]

        results.append({
            **base,
            "status": "descriptive_comparison",
            "first_period": first["period"],
            "latest_period": latest["period"],
            "first_resistance_percentage": round(rates[0], 4),
            "latest_resistance_percentage": round(rates[-1], 4),
            "change_percentage_points": change,
            "direction": direction,
            "slope_pp_per_year": round(slope, 4),
            "first_tested_count": first["tested_count"],
            "latest_tested_count": latest["tested_count"],
            "consecutive_change_count": len(consecutive_changes),
            "consecutive_changes": consecutive_changes[-5:],
            "history_truncated": len(consecutive_changes) > 5,
        })

    return results


def analyze_trends(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    results = trend_rows(dataset)

    return {
        "method": "Endpoint comparison and descriptive linear regression",
        "result_count": len(results),
        "returned_count": min(len(results), MAX_RESULT_ROWS),
        "truncated": len(results) > MAX_RESULT_ROWS,
        "results": results[:MAX_RESULT_ROWS],
        "limitations": [
            "Trend direction describes first-to-last change.",
            "Regression slope is descriptive, not a forecast.",
            "Periods are equally weighted in regression.",
            "Statistical significance is not established.",
            "Only five recent consecutive changes are returned.",
            "Sample threshold is provisional.",
            "AST breakpoint and sampling comparability require review.",
            "Natural-language filtering is not implemented.",
            "Results do not establish an outbreak.",
        ],
    }
