"""Privacy-conscious dataset preview and quality summary."""

import math

import pandas as pd

from data_engineering.text_utils import is_missing_text


PREVIEW_VERSION = "1.0.0"

MAX_PREVIEW_ROWS = 20

SAFE_PREVIEW_COLUMNS = frozenset({
    "organism",
    "antibiotic",
    "ast_result",
    "mic_unit",
    "zone_unit",
    "specimen_type",
    "reporting_year",
    "reporting_frequency",
    "number_tested",
    "number_resistant",
    "number_susceptible",
    "number_intermediate",
    "resistance_percentage",
    "reported_resistance_percentage",
    "susceptibility_percentage",
    "intermediate_percentage",
    "breakpoint_standard",
})


def serialize_value(value):

    if is_missing_text(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    if isinstance(value, (str, int, bool)):
        return value

    return str(value)


def generate_preview(
    data,
    *,
    preview_rows=5,
    preview_columns=None,
    disclosure_authorized=False,
):
    """Generate schema summary and optional restricted preview."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if not data.columns.is_unique:
        raise ValueError("Duplicate columns are not supported.")

    if any(
        not isinstance(column, str)
        or not column.strip()
        for column in data.columns
    ):
        raise ValueError("Column names must be nonempty strings.")

    if (
        isinstance(preview_rows, bool)
        or not isinstance(preview_rows, int)
        or not 0 <= preview_rows <= MAX_PREVIEW_ROWS
    ):
        raise ValueError("Preview rows must be between 0 and 20.")

    if not isinstance(disclosure_authorized, bool):
        raise TypeError("Disclosure authorization must be boolean.")

    if preview_columns is None:
        preview_columns = []

    if not isinstance(preview_columns, (list, tuple)):
        raise TypeError("Preview columns must be a list or tuple.")

    if any(not isinstance(c, str) for c in preview_columns):
        raise TypeError("Preview column names must be strings.")

    requested = list(dict.fromkeys(preview_columns))

    original = data.copy(deep=True)

    profiles = []
    total_missing = 0

    for column in data.columns:

        missing = sum(
            is_missing_text(value)
            for value in data[column]
        )

        total_missing += missing

        profiles.append({
            "column": column,
            "data_type": str(data[column].dtype),
            "missing_count": int(missing),
            "non_missing_count": int(len(data) - missing),
            "missing_percentage": (
                round(missing / len(data) * 100, 2)
                if len(data)
                else None
            ),
        })

    total_cells = len(data) * len(data.columns)

    allowed = [
        column for column in requested
        if column in SAFE_PREVIEW_COLUMNS
        and column in data.columns
    ]

    blocked = [
        column for column in requested
        if column not in allowed
    ]

    sample_records = []

    if disclosure_authorized and allowed and preview_rows:

        for record in data[allowed].head(
            preview_rows
        ).to_dict(orient="records"):

            sample_records.append({
                column: serialize_value(value)
                for column, value in record.items()
            })

    pd.testing.assert_frame_equal(original, data)

    return {
        "preview_version": PREVIEW_VERSION,
        "record_count": len(data),
        "column_count": len(data.columns),
        "columns": list(data.columns),
        "column_profiles": profiles,
        "total_cells": total_cells,
        "total_missing_cells": int(total_missing),
        "completeness_percentage": (
            round(
                (total_cells - total_missing)
                / total_cells * 100,
                2,
            )
            if total_cells
            else None
        ),
        "potential_redundant_records": (
            int(data.duplicated().sum())
            if total_cells
            else 0
        ),
        "preview_rows_requested": preview_rows,
        "preview_rows_returned": len(sample_records),
        "requested_preview_columns": requested,
        "allowed_preview_columns": allowed,
        "blocked_preview_columns": blocked,
        "sample_records": sample_records,
        "preview_mode": (
            "RESTRICTED_SAMPLE"
            if sample_records
            else "SCHEMA_ONLY"
        ),
        "disclosure_authorized_by_caller": (
            disclosure_authorized
        ),
        "privacy_review_status": "NOT_ESTABLISHED",
        "original_dataframe_preserved": True,
        "records_removed": 0,
        "values_modified": 0,
        "analytics_approved": False,
        "production_approved": False,
    }
