"""Historical-baseline anomaly screening."""

from statistics import mean, stdev

from agent.data_contract import AMRDataset
from ml_risk.common import (
    grouped_rows,
    group_metadata,
    comparability_issue,
    result_envelope,
)
from ml_risk.config import (
    MIN_ANOMALY_HISTORY,
    ANOMALY_MIN_INCREASE_PP,
    ANOMALY_Z_THRESHOLD,
    ANOMALY_STD_FLOOR,
)


def anomaly_rows(dataset):
    results = []

    for _, rows in grouped_rows(dataset):
        base = group_metadata(rows)

        issue = comparability_issue(
            rows,
            MIN_ANOMALY_HISTORY + 1,
        )

        if issue:
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": issue,
                "is_anomaly": None,
            })
            continue

        history = [
            row["resistant_count"]
            / row["tested_count"] * 100
            for row in rows[:-1]
        ]

        latest = (
            rows[-1]["resistant_count"]
            / rows[-1]["tested_count"] * 100
        )

        baseline = mean(history)
        historical_sd = stdev(history)

        effective_sd = max(
            historical_sd,
            ANOMALY_STD_FLOOR,
        )

        increase = latest - baseline
        z_score = increase / effective_sd

        flagged = (
            increase >= ANOMALY_MIN_INCREASE_PP
            and z_score >= ANOMALY_Z_THRESHOLD
        )

        results.append({
            **base,
            "status": "screened",
            "latest_period": rows[-1]["period"],
            "latest_resistance_percentage": round(latest, 4),
            "historical_mean_percentage": round(baseline, 4),
            "historical_std": round(historical_sd, 4),
            "effective_std": round(effective_sd, 4),
            "increase_percentage_points": round(increase, 4),
            "z_score": round(z_score, 4),
            "historical_period_count": len(history),
            "is_anomaly": flagged,
            "anomaly_type": (
                "unusual_increase" if flagged else "not_flagged"
            ),
        })

    return results


def detect_anomalies(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    return result_envelope(
        "Historical baseline and standardized deviation screening",
        anomaly_rows(dataset),
        [
            "Latest period is excluded from the historical baseline.",
            "Thresholds are provisional surveillance heuristics.",
            "Only upward anomalies are screened.",
            "Historical trends and seasonality are not adjusted.",
            "A flag does not confirm an outbreak.",
            "Sampling and AST comparability require review.",
            "Natural-language filtering is pending.",
        ],
    )
