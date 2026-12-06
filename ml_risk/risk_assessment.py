"""Transparent provisional surveillance risk classification."""

from agent.data_contract import AMRDataset
from ml_risk.common import (
    grouped_rows,
    group_metadata,
    comparability_issue,
    result_envelope,
)
from ml_risk.anomaly_detection import anomaly_rows
from ml_risk.config import (
    RISK_MEDIUM_THRESHOLD,
    RISK_HIGH_THRESHOLD,
    RISK_CRITICAL_THRESHOLD,
    RISK_TREND_THRESHOLD_PP,
)

RISK_ORDER = {
    "Unassessed": -1,
    "Low": 0,
    "Medium": 1,
    "High": 2,
    "Critical": 3,
}


def evidence_key(row):
    return (
        row["bacteria"].casefold(),
        row["antibiotic"].casefold(),
        row["location"].casefold(),
        row["ast_standard"],
    )


def risk_rows(dataset):
    anomalies = {
        evidence_key(row): row
        for row in anomaly_rows(dataset)
    }

    results = []

    for key, rows in grouped_rows(dataset):
        base = group_metadata(rows)
        latest = rows[-1]

        issue = comparability_issue(rows, 1)

        if issue:
            results.append({
                **base,
                "risk_level": "Unassessed",
                "status": "insufficient_data",
                "reasons": [issue],
            })
            continue

        rate = (
            latest["resistant_count"]
            / latest["tested_count"] * 100
        )

        if rate >= RISK_CRITICAL_THRESHOLD:
            level = "Critical"
        elif rate >= RISK_HIGH_THRESHOLD:
            level = "High"
        elif rate >= RISK_MEDIUM_THRESHOLD:
            level = "Medium"
        else:
            level = "Low"

        reasons = [
            f"Latest observed resistance is {rate:.2f}% "
            f"among {latest['tested_count']} tested isolates.",
            f"Provisional resistance band is {level}.",
        ]

        change = None

        if comparability_issue(rows, 2) is None:
            previous = rows[-2]

            previous_rate = (
                previous["resistant_count"]
                / previous["tested_count"] * 100
            )

            change = rate - previous_rate

            reasons.append(
                f"Change from previous period: {change:+.2f} "
                "percentage points."
            )

        anomaly = anomalies.get(key, {})
        anomaly_flag = anomaly.get("is_anomaly")

        if anomaly_flag is True:
            reasons.append(
                "Historical anomaly screening flagged "
                "an unusual resistance increase."
            )

        if (
            change is not None
            and change >= RISK_TREND_THRESHOLD_PP
        ) or anomaly_flag is True:

            if level == "Low":
                level = "Medium"
                reasons.append(
                    "Priority raised due to increasing resistance."
                )
            elif level == "Medium":
                level = "High"
                reasons.append(
                    "Priority raised due to increasing resistance."
                )

        results.append({
            **base,
            "status": "assessed",
            "risk_level": level,
            "latest_period": latest["period"],
            "latest_resistance_percentage": round(rate, 4),
            "latest_tested_count": latest["tested_count"],
            "resistance_ci_95": latest["resistance_ci_95"],
            "previous_change_percentage_points": (
                round(change, 4)
                if change is not None
                else None
            ),
            "anomaly_detected": anomaly_flag,
            "reasons": reasons,
        })

    return results


def assess_risk(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    rows = risk_rows(dataset)

    rows.sort(
        key=lambda row: RISK_ORDER[row["risk_level"]],
        reverse=True,
    )

    assessed = [
        row for row in rows
        if row["risk_level"] != "Unassessed"
    ]

    overall = (
        assessed[0]["risk_level"]
        if assessed
        else "Unassessed"
    )

    reasons = (
        [
            "Highest provisional surveillance priority "
            "among assessed groups is " + overall + ".",
            f"{len(assessed)} of {len(rows)} groups assessed.",
        ]
        if assessed
        else ["No groups meet the assessment requirements."]
    )

    result = result_envelope(
        "Provisional resistance bands with upward trend screening",
        rows,
        [
            "Risk categories are unvalidated project heuristics.",
            "Risk means surveillance review priority.",
            "It does not represent individual patient risk.",
            "Critical does not establish a clinical emergency.",
            "Unknown AST standards and small samples are unassessed.",
            "Forecasts do not independently trigger risk escalation.",
            "Natural-language filtering is pending.",
        ],
    )

    result.update({
        "risk_level": overall,
        "reasons": reasons,
        "assessed_group_count": len(assessed),
        "unassessed_group_count": len(rows) - len(assessed),
        "risk_counts": {
            level: sum(
                row["risk_level"] == level
                for row in rows
            )
            for level in RISK_ORDER
        },
    })

    return result
