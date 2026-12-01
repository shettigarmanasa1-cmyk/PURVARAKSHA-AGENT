"""Shared grouping and result utilities."""

from collections import defaultdict

from ml_risk.config import (
    MIN_SAMPLE_SIZE,
    MAX_RESULT_ROWS,
)
from ml_risk.resistance import resistance_rows


def grouped_rows(dataset):
    groups = defaultdict(list)

    for row in resistance_rows(dataset):
        key = (
            row["bacteria"].casefold(),
            row["antibiotic"].casefold(),
            row["location"].casefold(),
            row["ast_standard"],
        )
        groups[key].append(row)

    for key, rows in sorted(groups.items()):
        rows.sort(key=lambda row: row["period"])
        yield key, rows


def group_metadata(rows):
    first = rows[0]

    return {
        "bacteria": first["bacteria"],
        "antibiotic": first["antibiotic"],
        "location": first["location"],
        "ast_standard": first["ast_standard"],
        "period_count": len(rows),
    }


def comparability_issue(rows, minimum_periods):
    if len(rows) < minimum_periods:
        return f"At least {minimum_periods} periods are required."

    if rows[0]["ast_standard"] not in {"CLSI", "EUCAST"}:
        return "AST standard comparability requires review."

    if any(
        row["tested_count"] < MIN_SAMPLE_SIZE
        for row in rows
    ):
        return "One or more periods have small samples."

    return None


def result_envelope(method, rows, limitations):
    return {
        "method": method,
        "result_count": len(rows),
        "returned_count": min(len(rows), MAX_RESULT_ROWS),
        "truncated": len(rows) > MAX_RESULT_ROWS,
        "results": rows[:MAX_RESULT_ROWS],
        "limitations": limitations,
    }
