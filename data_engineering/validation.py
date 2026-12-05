"""Non-destructive quality assessment for AMR datasets."""

import math
from collections import Counter

import pandas as pd

from data_engineering.text_utils import is_missing_text


VALID_AST_RESULTS = {"S", "I", "R"}

AST_COLUMNS = {
    "ast_result",
    "ast_category",
}

IDENTIFIER_COLUMNS = {
    "record_id",
    "organism",
    "bacteria",
    "antibiotic",
    "specimen_type",
}

COUNT_COLUMNS = {
    "number_tested",
    "total_tested",
    "number_resistant",
    "resistant",
    "number_susceptible",
    "number_intermediate",
}

PERCENTAGE_COLUMNS = {
    "resistance_percentage",
    "reported_resistance_percentage",
    "susceptibility_percentage",
    "intermediate_percentage",
}

MEASUREMENT_COLUMNS = {
    "mic",
    "mic_value",
    "zone_diameter",
}


def normalize_column(value):

    return str(value).strip().casefold()


def parse_number(value):

    if isinstance(value, bool):
        return None

    try:

        number = float(str(value).strip())

    except (ValueError, TypeError, OverflowError):

        return None

    if not math.isfinite(number):
        return None

    return number


def validate_dataset(
    data,
    metadata=None,
    *,
    required_columns=None
):

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame")

    metadata = metadata or {}

    required_columns = required_columns or []

    columns = list(data.columns)

    if not all(
        isinstance(column, str)
        for column in columns
    ):
        raise ValueError("Column names must be text")

    normalized_columns = [
        normalize_column(column)
        for column in columns
    ]

    if not all(normalized_columns):
        raise ValueError("Empty column name detected")

    if len(normalized_columns) != len(
        set(normalized_columns)
    ):
        raise ValueError("Duplicate column names detected")

    references = metadata.get(
        "source_row_references"
    )

    if references is not None:

        if len(references) != len(data):
            raise ValueError(
                "Source row reference count mismatch"
            )

    issues = []
    column_profiles = []

    def add_issue(
        code,
        *,
        severity="REVIEW",
        column=None,
        position=None
    ):

        issue = {
            "issue_code": code,
            "severity": severity,
            "column": column,
            "record_position": (
                position + 1
                if position is not None
                else None
            ),
            "source_reference": (
                references[position]
                if references is not None
                and position is not None
                else None
            ),
        }

        issues.append(issue)

    if data.empty:

        add_issue(
            "EMPTY_DATASET",
            severity="ERROR"
        )

    missing_required_columns = [
        column
        for column in required_columns
        if normalize_column(column)
        not in normalized_columns
    ]

    for column in missing_required_columns:

        add_issue(
            "MISSING_REQUIRED_COLUMN",
            severity="ERROR",
            column=column
        )

    required_names = {
        normalize_column(column)
        for column in required_columns
    }

    missing_masks = {}

    for column in columns:

        normalized = normalize_column(column)

        series = data[column]

        missing_mask = series.map(
            is_missing_text
        ).astype(bool)

        missing_masks[normalized] = missing_mask

        missing_count = int(missing_mask.sum())

        nonmissing_count = len(series) - missing_count

        column_profiles.append({
            "column": column,
            "normalized_column": normalized,
            "missing_count": missing_count,
            "nonmissing_count": nonmissing_count,
            "missing_percentage": (
                round(
                    missing_count / len(series) * 100,
                    4
                )
                if len(series)
                else None
            ),
            "distinct_nonmissing_values": int(
                series[~missing_mask].nunique()
            ),
        })

        if len(series) and missing_count == len(series):

            add_issue(
                "ENTIRE_COLUMN_MISSING",
                column=column
            )

        for position, value in enumerate(series):

            if missing_mask.iloc[position]:

                if (
                    normalized in IDENTIFIER_COLUMNS
                    or normalized in required_names
                ):

                    add_issue(
                        "MISSING_REQUIRED_VALUE",
                        column=column,
                        position=position
                    )

                continue

            if normalized in AST_COLUMNS:

                if str(value).strip().upper() not in VALID_AST_RESULTS:

                    add_issue(
                        "INVALID_AST_CATEGORY",
                        column=column,
                        position=position
                    )

            elif normalized in COUNT_COLUMNS:

                number = parse_number(value)

                if (
                    number is None
                    or number < 0
                    or not number.is_integer()
                ):

                    add_issue(
                        "INVALID_COUNT",
                        column=column,
                        position=position
                    )

            elif normalized in PERCENTAGE_COLUMNS:

                number = parse_number(value)

                if (
                    number is None
                    or not 0 <= number <= 100
                ):

                    add_issue(
                        "INVALID_PERCENTAGE",
                        column=column,
                        position=position
                    )

            elif normalized in MEASUREMENT_COLUMNS:

                number = parse_number(value)

                if number is None or number < 0:

                    add_issue(
                        "MEASUREMENT_REQUIRES_REVIEW",
                        column=column,
                        position=position
                    )

    duplicate_mask = data.duplicated(
        keep=False
    )

    redundant_mask = data.duplicated(
        keep="first"
    )

    for position, duplicate in enumerate(
        duplicate_mask
    ):

        if duplicate:

            add_issue(
                "POTENTIAL_EXACT_DUPLICATE",
                position=position
            )

    lookup = dict(
        zip(normalized_columns, columns)
    )

    if "record_id" in lookup:

        series = data[lookup["record_id"]]

        normalized_ids = series.map(
            lambda value: (
                None
                if is_missing_text(value)
                else str(value).strip()
            )
        )

        repeated_ids = (
            normalized_ids.notna()
            & normalized_ids.duplicated(keep=False)
        )

        for position, repeated in enumerate(
            repeated_ids
        ):

            if repeated:

                add_issue(
                    "REPEATED_RECORD_ID",
                    column=lookup["record_id"],
                    position=position
                )

    tested_column = next(
        (
            lookup[name]
            for name in (
                "number_tested",
                "total_tested"
            )
            if name in lookup
        ),
        None
    )

    resistant_column = next(
        (
            lookup[name]
            for name in (
                "number_resistant",
                "resistant"
            )
            if name in lookup
        ),
        None
    )

    tested_alias_count = sum(
        name in lookup
        for name in ("number_tested", "total_tested")
    )

    resistant_alias_count = sum(
        name in lookup
        for name in ("number_resistant", "resistant")
    )

    if (
        tested_column
        and resistant_column
        and tested_alias_count == 1
        and resistant_alias_count == 1
    ):

        for position, (tested, resistant) in enumerate(
            zip(
                data[tested_column],
                data[resistant_column]
            )
        ):

            tested = parse_number(tested)
            resistant = parse_number(resistant)

            if tested is None or resistant is None:
                continue

            if resistant > tested:

                add_issue(
                    "RESISTANT_EXCEEDS_TESTED",
                    severity="ERROR",
                    column=resistant_column,
                    position=position
                )

    alias_groups = {
        "organism": ("organism", "bacteria"),
        "number_tested": ("number_tested", "total_tested"),
        "number_resistant": ("number_resistant", "resistant"),
        "mic_value": ("mic_value", "mic"),
        "ast_result": ("ast_result", "ast_category"),
    }

    ambiguous_fields = set()

    for field, aliases in alias_groups.items():

        present = [
            lookup[name]
            for name in aliases
            if name in lookup
        ]

        if len(present) > 1:

            ambiguous_fields.add(field)

            add_issue(
                "CONFLICTING_COLUMN_ALIASES",
                severity="ERROR",
                column=field
            )

    def valid_count(value):

        number = parse_number(value)

        if (
            number is None
            or number < 0
            or not number.is_integer()
        ):
            return None

        return number

    if (
        tested_column
        and "number_tested" not in ambiguous_fields
    ):

        susceptible_column = lookup.get(
            "number_susceptible"
        )

        intermediate_column = lookup.get(
            "number_intermediate"
        )

        percentage_columns = [
            lookup[name]
            for name in (
                "resistance_percentage",
                "reported_resistance_percentage"
            )
            if name in lookup
        ]

        for position in range(len(data)):

            tested = valid_count(
                data[tested_column].iloc[position]
            )

            if tested is None:
                continue

            resistant = (
                valid_count(
                    data[resistant_column].iloc[position]
                )
                if resistant_column
                and "number_resistant" not in ambiguous_fields
                else None
            )

            susceptible = (
                valid_count(
                    data[susceptible_column].iloc[position]
                )
                if susceptible_column
                else None
            )

            intermediate = (
                valid_count(
                    data[intermediate_column].iloc[position]
                )
                if intermediate_column
                else None
            )

            if (
                susceptible is not None
                and susceptible > tested
            ):

                add_issue(
                    "SUSCEPTIBLE_EXCEEDS_TESTED",
                    severity="ERROR",
                    column=susceptible_column,
                    position=position
                )

            if (
                intermediate is not None
                and intermediate > tested
            ):

                add_issue(
                    "INTERMEDIATE_EXCEEDS_TESTED",
                    severity="ERROR",
                    column=intermediate_column,
                    position=position
                )

            known_counts = [
                value
                for value in (
                    resistant,
                    susceptible,
                    intermediate
                )
                if value is not None
            ]

            if (
                len(known_counts) >= 2
                and sum(known_counts) > tested
            ):

                add_issue(
                    "AST_COUNTS_EXCEED_TESTED",
                    severity="ERROR",
                    position=position
                )

            for percentage_column in percentage_columns:

                percentage = parse_number(
                    data[percentage_column].iloc[position]
                )

                if (
                    percentage is None
                    or not 0 <= percentage <= 100
                ):
                    continue

                if tested == 0:

                    add_issue(
                        "PERCENTAGE_WITH_ZERO_DENOMINATOR",
                        severity="ERROR",
                        column=percentage_column,
                        position=position
                    )

                    continue

                if resistant is None:
                    continue

                if resistant > tested:
                    continue

                calculated = resistant / tested * 100

                if abs(calculated - percentage) > 0.50000001:

                    add_issue(
                        "RESISTANCE_PERCENTAGE_MISMATCH",
                        column=percentage_column,
                        position=position
                    )

    affected_records = {
        issue["record_position"]
        for issue in issues
        if issue["record_position"] is not None
    }

    issue_counts = Counter(
        issue["issue_code"]
        for issue in issues
    )

    error_count = sum(
        issue["severity"] == "ERROR"
        for issue in issues
    )

    if error_count:

        status = "STRUCTURAL_VALIDATION_FAILED"

    elif issues:

        status = "REVIEW_REQUIRED"

    else:

        status = "STRUCTURAL_SCREEN_PASSED"

    return {
        "record_count": len(data),
        "column_count": len(columns),
        "total_missing_cells": sum(
            profile["missing_count"]
            for profile in column_profiles
        ),
        "missing_required_columns": missing_required_columns,
        "duplicate_group_records": int(
            duplicate_mask.sum()
        ),
        "potential_redundant_records": int(
            redundant_mask.sum()
        ),
        "affected_record_count": len(
            affected_records
        ),
        "issue_count": len(issues),
        "error_count": error_count,
        "issue_counts": dict(issue_counts),
        "column_profiles": column_profiles,
        "issues": issues,
        "validation_status": status,
        "source_sha256": metadata.get(
            "source_sha256"
        ),
        "source_row_tracking": (
            references is not None
        ),
        "records_removed": 0,
        "values_modified": 0,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
    }
