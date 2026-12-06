"""Structural compatibility helpers for the AMR agent contract."""

from datetime import date
from decimal import Decimal, InvalidOperation
import re

import pandas as pd
from pydantic import ValidationError

from agent.data_contract import AMRRecord
from data_engineering.text_utils import is_missing_text


COUNT_FIELDS = {
    "number_tested": "tested_count",
    "number_resistant": "resistant_count",
    "number_intermediate": "intermediate_count",
    "number_susceptible": "susceptible_count",
}


def normalize_integer(value, *, minimum=0):
    """Normalize an explicitly supplied whole number."""

    if isinstance(value, bool) or is_missing_text(value):
        raise ValueError("Missing or invalid integer.")

    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid numeric value.") from None

    if not number.is_finite():
        raise ValueError("Non-finite numeric value.")

    if number != number.to_integral_value():
        raise ValueError("Fractional counts are not permitted.")

    if number < minimum:
        raise ValueError("Value is below the permitted minimum.")

    return int(number)


def normalize_reporting_year(value):
    """Normalize a reporting year without inventing a date."""

    year = normalize_integer(value, minimum=1900)

    if year > date.today().year:
        raise ValueError("Future reporting year.")

    return year


def normalize_text(value):
    """Require an explicitly supplied text value."""

    if not isinstance(value, str) or is_missing_text(value):
        raise ValueError("Required text value is missing or invalid.")

    return value.strip()


def normalize_period(value):
    """Require an explicit ISO surveillance date."""

    if type(value) is date:
        period = value
    elif isinstance(value, str):
        value = value.strip()

        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Explicit ISO surveillance date required.")

        period = date.fromisoformat(value)
    else:
        raise ValueError("Explicit surveillance date required.")

    if period > date.today():
        raise ValueError("Future surveillance period.")

    return period


def normalize_ast_standard(value):
    """Normalize recognized AST interpretation standards."""

    if is_missing_text(value):
        return "Unknown"

    text = normalize_text(value).casefold()

    standards = {
        "clsi": "CLSI",
        "eucast": "EUCAST",
        "other": "Other",
        "unknown": "Unknown",
    }

    if text not in standards:
        raise ValueError("Unsupported AST interpretation standard.")

    return standards[text]


def validate_candidate_record(row):
    """Check one explicitly aggregated record against AMRRecord.

    Structural validation does not authorize analytical use.
    No missing counts, dates or locations are inferred.
    """

    if not isinstance(row, dict):
        raise TypeError("Expected a dictionary.")

    payload = {
        "period": normalize_period(row.get("period")),
        "bacteria": normalize_text(row.get("organism")),
        "antibiotic": normalize_text(row.get("antibiotic")),
        "location": normalize_text(row.get("location")),
        "ast_standard": normalize_ast_standard(
            row.get("breakpoint_standard")
        ),
    }

    for source, destination in COUNT_FIELDS.items():
        payload[destination] = normalize_integer(
            row.get(source),
            minimum=1 if source == "number_tested" else 0,
        )

    return AMRRecord.model_validate(payload)


def assess_agent_compatibility(data):
    """Assess structural record compatibility without releasing data."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if not data.columns.is_unique:
        raise ValueError("Duplicate column names are not permitted.")

    original = data.copy(deep=True)

    compatible = 0
    incompatible = 0
    seen = set()
    duplicate_count = 0

    for row in data.to_dict(orient="records"):
        try:
            record = validate_candidate_record(row)

            key = (
                record.period,
                record.bacteria.casefold(),
                record.antibiotic.casefold(),
                record.location.casefold(),
                record.ast_standard,
            )

            if key in seen:
                duplicate_count += 1
                incompatible += 1
                continue

            seen.add(key)
            compatible += 1

        except (ValueError, TypeError, ValidationError):
            incompatible += 1

    pd.testing.assert_frame_equal(original, data)

    if len(data) == 0:
        status = "EMPTY_DATASET"
    elif incompatible == 0:
        status = "STRUCTURAL_CONTRACT_MATCH"
    elif compatible == 0:
        status = "INCOMPATIBLE"
    else:
        status = "PARTIALLY_COMPATIBLE"

    return {
        "compatibility_status": status,
        "total_records": len(data),
        "compatible_records": compatible,
        "incompatible_records": incompatible,
        "duplicate_records": duplicate_count,
        "original_data_preserved": True,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }