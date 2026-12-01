"""Evidence-based surveillance review alerts."""

from hashlib import sha256

from agent.data_contract import AMRDataset
from ml_risk.common import result_envelope
from ml_risk.risk_assessment import (
    risk_rows,
    RISK_ORDER,
)
from ml_risk.explainability import explain_risk


def get_early_warnings(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    alerts = []

    for row in risk_rows(dataset):
        level = row["risk_level"]

        if level not in {"High", "Critical"}:
            continue

        identity = "|".join([
            dataset.dataset_id,
            row["bacteria"].casefold(),
            row["antibiotic"].casefold(),
            row["location"].casefold(),
            row["ast_standard"],
            row["latest_period"],
        ])

        alert_id = sha256(
            identity.encode("utf-8")
        ).hexdigest()[:24]

        alerts.append({
            "alert_id": alert_id,
            "alert_type": "surveillance_review",
            "risk_level": level,
            "bacteria": row["bacteria"],
            "antibiotic": row["antibiotic"],
            "location": row["location"],
            "ast_standard": row["ast_standard"],
            "period": row["latest_period"],
            "resistance_percentage": row[
                "latest_resistance_percentage"
            ],
            "tested_count": row["latest_tested_count"],
            "resistance_ci_95": row["resistance_ci_95"],
            "anomaly_detected": row["anomaly_detected"],
            "reasons": row["reasons"],
            "explanation": explain_risk(row),
            "synthetic": dataset.is_synthetic,
            "recommended_action": (
                "Review data quality, laboratory methods, "
                "sampling comparability and surveillance trends."
            ),
        })

    alerts.sort(
        key=lambda row: RISK_ORDER[row["risk_level"]],
        reverse=True,
    )

    result = result_envelope(
        "Evidence-based High and Critical surveillance screening",
        alerts,
        [
            "Alerts are generated using provisional rules.",
            "Synthetic alerts are demonstration outputs only.",
            "Alerts require expert surveillance review.",
            "An alert does not establish an outbreak.",
            "No alerts does not establish absence of resistance risk.",
        ],
    )

    result.update({
        "alert_count": len(alerts),
        "alerts": result["results"],
    })

    return result
