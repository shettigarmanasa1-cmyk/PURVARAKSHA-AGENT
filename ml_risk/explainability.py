"""Deterministic explanations grounded in analytical evidence."""


def explain_risk(row):
    level = row.get("risk_level", "Unassessed")

    if level == "Unassessed":
        return (
            "Surveillance priority could not be assessed. "
            + " ".join(row.get("reasons", []))
        )

    bacteria = row["bacteria"]
    antibiotic = row["antibiotic"]
    location = row["location"]
    rate = row["latest_resistance_percentage"]
    count = row["latest_tested_count"]

    explanation = (
        f"{bacteria} against {antibiotic} in {location} "
        f"has a provisional {level} surveillance priority. "
        f"Observed resistance is {rate:.2f}% "
        f"among {count} tested isolates. "
    )

    change = row.get(
        "previous_change_percentage_points"
    )

    if change is not None:
        explanation += (
            f"Resistance changed by {change:+.2f} "
            "percentage points from the previous period. "
        )

    if row.get("anomaly_detected") is True:
        explanation += (
            "Historical anomaly screening flagged "
            "an unusual increase. "
        )

    explanation += (
        "The result requires surveillance review "
        "and is not a clinical diagnosis."
    )

    return explanation
