"""Dataset-level safeguards for agent integration."""

import pandas as pd

from data_engineering.agent_compatibility import (
    assess_agent_compatibility,
    validate_candidate_record,
    normalize_text,
)


REQUIRED_COLUMNS = {
    "period",
    "organism",
    "antibiotic",
    "location",
    "number_tested",
    "number_resistant",
    "number_intermediate",
    "number_susceptible",
    "breakpoint_standard",
    "specimen",
    "reporting_frequency",
    "population_scope",
}


def assess_dataset_guard(data, *, metadata):
    """Assess eligibility for synthetic payload development.

    Real-world datasets remain blocked pending review.
    This function does not ingest or approve clinical data.
    """

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if not isinstance(metadata, dict):
        raise TypeError("Expected metadata dictionary.")

    if not data.columns.is_unique:
        raise ValueError("Duplicate columns are not permitted.")

    original = data.copy(deep=True)
    reasons = []

    compatibility = assess_agent_compatibility(data)

    missing = sorted(REQUIRED_COLUMNS - set(data.columns))
    unexpected = sorted(set(data.columns) - REQUIRED_COLUMNS)

    if missing:
        reasons.append("MISSING_REQUIRED_COLUMNS")

    if unexpected:
        reasons.append("UNREPRESENTED_COLUMNS")

    if data.empty:
        reasons.append("EMPTY_DATASET")

    if len(data) > 100000:
        reasons.append("AGENT_RECORD_LIMIT_EXCEEDED")

    if metadata.get("is_synthetic") is not True:
        reasons.append("REAL_DATA_REVIEW_REQUIRED")

    if metadata.get("aggregation_level") != "aggregate":
        reasons.append("AGGREGATION_NOT_ESTABLISHED")

    if metadata.get("counts_are_exact") is not True:
        reasons.append("EXACT_COUNTS_NOT_ESTABLISHED")

    if metadata.get("period_semantics") != "month_start":
        reasons.append("PERIOD_SEMANTICS_NOT_ESTABLISHED")

    if metadata.get("non_overlapping_populations") is not True:
        reasons.append("POPULATION_OVERLAP_NOT_RESOLVED")

    if (
        compatibility["compatibility_status"]
        != "STRUCTURAL_CONTRACT_MATCH"
    ):
        reasons.append("RECORD_COMPATIBILITY_FAILED")

    context = {}

    for column in (
        "specimen",
        "reporting_frequency",
        "population_scope",
    ):
        if column not in data.columns:
            continue

        try:
            values = {
                normalize_text(value).casefold()
                for value in data[column].tolist()
            }
        except ValueError:
            reasons.append(
                f"INVALID_{column.upper()}"
            )
            continue

        if len(values) != 1:
            reasons.append(
                f"INCONSISTENT_{column.upper()}"
            )
        else:
            context[column] = next(iter(values))

    if context.get("reporting_frequency") != "monthly":
        reasons.append("MONTHLY_FREQUENCY_REQUIRED")

    if (
        compatibility["compatibility_status"]
        == "STRUCTURAL_CONTRACT_MATCH"
    ):
        records = [
            validate_candidate_record(row)
            for row in data.to_dict(orient="records")
        ]

        standards = {
            record.ast_standard
            for record in records
        }

        if len(standards) != 1:
            reasons.append("MIXED_AST_STANDARDS")

        if not standards.issubset({"CLSI", "EUCAST"}):
            reasons.append("AST_STANDARD_REVIEW_REQUIRED")

        if any(record.period.day != 1 for record in records):
            reasons.append("INVALID_MONTH_START")

    pd.testing.assert_frame_equal(original, data)

    eligible = not reasons

    return {
        "guard_status": (
            "SYNTHETIC_PAYLOAD_CANDIDATE"
            if eligible
            else "BLOCKED"
        ),
        "total_records": len(data),
        "missing_columns": missing,
        "unexpected_columns": unexpected,
        "blocking_reasons": reasons,
        "dataset_context": context,
        "record_compatibility": compatibility,
        "synthetic_payload_candidate": eligible,
        "original_data_preserved": True,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }