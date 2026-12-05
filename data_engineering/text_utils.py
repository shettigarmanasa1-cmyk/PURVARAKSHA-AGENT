
"""
PURVARAKSHA - Member 1

Shared text normalization and missing-value
validation utilities for AMR data engineering.

Original source values must remain preserved.
"""

import pandas as pd


MISSING_TEXT_VALUES = frozenset({
    "",
    "nan",
    "none",
    "null",
    "<na>",
    "na",
    "n/a",
    "unknown",
    "not available",
    "not provided",
    "not reported",
    "not specified",
    "missing",
    "-"
})


def is_missing_text(value):
    """
    Detect missing scalar values and common
    textual placeholders.
    """

    if not pd.api.types.is_scalar(value):

        raise TypeError(
            "Expected a scalar value"
        )

    if pd.isna(value):

        return True

    normalized = " ".join(
        str(value).strip().split()
    ).casefold()

    return normalized in MISSING_TEXT_VALUES


def clean_text(value):
    """
    Return stripped text.

    Missing values become empty strings.
    Original capitalization is preserved.
    """

    if is_missing_text(value):

        return ""

    return str(value).strip()


def normalize_whitespace(value):
    """
    Remove unnecessary whitespace while
    preserving capitalization.
    """

    return " ".join(
        clean_text(value).split()
    )


def normalize_casefold(value):
    """
    Normalize whitespace and capitalization
    for comparison and grouping.
    """

    return normalize_whitespace(
        value
    ).casefold()


def normalize_identifier(value):
    """
    Normalize identifiers without changing
    their capitalization or internal content.
    """

    return clean_text(value)
