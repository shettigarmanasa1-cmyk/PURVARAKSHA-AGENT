"""Conservative temporal assessment for AMR datasets."""

import re
from collections import Counter
from datetime import date

import pandas as pd

from data_engineering.column_mapper import map_columns
from data_engineering.text_utils import is_missing_text


SUPPORTED_FREQUENCIES = {
    "daily",
    "weekly",
    "monthly",
    "quarterly",
    "semiannual",
    "annual",
    "irregular",
    "unknown",
}

FREQUENCY_ALIASES = {
    "yearly": "annual",
    "half-yearly": "semiannual",
    "semi-annual": "semiannual",
}

MIN_FORECAST_OBSERVATIONS = 6
MIN_ANOMALY_OBSERVATIONS = 5


def clean(value):

    if is_missing_text(value):
        return ""

    return str(value).strip()


def normalize_frequency(value):

    value = clean(value).casefold()

    value = FREQUENCY_ALIASES.get(value, value)

    if value in SUPPORTED_FREQUENCIES:
        return value

    return "unknown"


def parse_year(value):

    value = clean(value)

    if not re.fullmatch(r"\d{4}(?:\.0+)?", value):
        return None

    year = int(float(value))

    if not 1900 <= year <= date.today().year:
        return None

    return year


def parse_date(value):

    value = clean(value)

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None

    try:
        parsed = date.fromisoformat(value)

        if parsed > date.today():
            return None

        return parsed

    except ValueError:
        return None


def parse_month(value):

    value = clean(value)

    if not re.fullmatch(r"\d{4}-\d{2}", value):
        return None

    try:
        parsed = pd.Period(value, freq="M")

        current = pd.Period(date.today(), freq="M")

        if parsed > current or parsed.year < 1900:
            return None

        return parsed

    except (ValueError, TypeError):
        return None


def assess_record(row):

    frequency = normalize_frequency(
        row.get("reporting_frequency")
    )

    issues = []

    raw_frequency = clean(
        row.get("reporting_frequency")
    )

    if raw_frequency and frequency == "unknown":

        issues.append(
            "UNKNOWN_REPORTING_FREQUENCY"
        )

    years = set()

    for field in (
        "reporting_year",
        "collection_year",
    ):

        value = row.get(field)

        if not clean(value):
            continue

        parsed = parse_year(value)

        if parsed is None:

            issues.append(
                "INVALID_YEAR:" + field
            )

        else:
            years.add(parsed)

    for field in (
        "collection_date",
        "period_start",
        "period_end",
    ):

        value = row.get(field)

        if not clean(value):
            continue

        parsed = parse_date(value)

        if parsed is None:

            issues.append(
                "INVALID_DATE:" + field
            )

        else:
            years.add(parsed.year)

    start = parse_date(
        row.get("period_start")
    )

    end = parse_date(
        row.get("period_end")
    )

    if start and end and start > end:

        issues.append(
            "REVERSED_REPORTING_PERIOD"
        )

    if bool(start) != bool(end):

        issues.append(
            "INCOMPLETE_REPORTING_PERIOD"
        )

    months = set()

    for field in (
        "month",
        "Month",
        "reporting_period",
        "reporting_period_id",
    ):

        value = clean(row.get(field))

        if not value:
            continue

        parsed_month = parse_month(value)

        if parsed_month is not None:

            months.add(parsed_month)

            years.add(parsed_month.year)

            continue

        parsed_year = parse_year(value)

        if parsed_year is not None:

            years.add(parsed_year)

            if frequency == "monthly":

                issues.append(
                    "YEAR_ONLY_MONTHLY_PERIOD"
                )

            continue

        match = re.fullmatch(
            r"(\d{4})-(ANNUAL|H[12]|Q[1-4])",
            value.upper()
        )

        if match:

            parsed_year = parse_year(
                match.group(1)
            )

            if parsed_year is not None:
                years.add(parsed_year)
            else:
                issues.append(
                    "INVALID_REPORTING_PERIOD_YEAR"
                )

            expected = (
                "annual"
                if match.group(2) == "ANNUAL"
                else "semiannual"
                if match.group(2).startswith("H")
                else "quarterly"
            )

            if frequency not in {
                expected,
                "unknown"
            }:

                issues.append(
                    "REPORTING_PERIOD_FREQUENCY_CONFLICT"
                )

        elif frequency == "monthly":

            issues.append(
                "INVALID_MONTHLY_PERIOD"
            )

    if len(years) > 1:

        issues.append(
            "CONFLICTING_TEMPORAL_YEARS"
        )

    if len(months) > 1:

        issues.append(
            "CONFLICTING_MONTH_FIELDS"
        )

    if months and frequency not in {
        "monthly",
        "unknown"
    }:

        issues.append(
            "MONTH_FREQUENCY_CONFLICT"
        )

    if frequency == "monthly" and not months:

        issues.append(
            "MONTHLY_PERIOD_NOT_ESTABLISHED"
        )

    year = (
        next(iter(years))
        if len(years) == 1
        else None
    )

    month = (
        next(iter(months))
        if len(months) == 1
        else None
    )

    return {
        "frequency": frequency,
        "year": year,
        "month": month,
        "issues": sorted(set(issues)),
    }


def assess_monthly_groups(mapped, assessments):

    groups = {}

    context_fields = (
        "source_id",
        "laboratory_id",
        "country",
        "specimen_type",
        "care_setting",
        "antibiotic_level",
        "age_group",
    )

    for row, assessment in zip(
        mapped.to_dict(orient="records"),
        assessments
    ):

        if assessment["frequency"] != "monthly":
            continue

        organism = clean(row.get("organism"))

        antibiotic = clean(row.get("antibiotic"))

        if not organism or not antibiotic:
            continue

        context = tuple(
            clean(row.get(field))
            for field in context_fields
        )

        key = (organism, antibiotic, *context)

        groups.setdefault(key, []).append(
            assessment
        )

    results = []

    for key, observations in groups.items():

        months = [
            item["month"]
            for item in observations
            if item["month"] is not None
        ]

        unique_months = sorted(set(months))

        reasons = []

        if any(
            item["issues"]
            for item in observations
        ):

            reasons.append(
                "TEMPORAL_RECORD_ISSUES"
            )

        if len(months) != len(unique_months):

            reasons.append(
                "DUPLICATE_MONTHLY_OBSERVATIONS"
            )

        if len(months) != len(observations):

            reasons.append(
                "MISSING_MONTHLY_PERIODS"
            )

        missing_months = []

        if unique_months:

            expected = pd.period_range(
                unique_months[0],
                unique_months[-1],
                freq="M"
            )

            observed = set(unique_months)

            missing_months = [
                str(month)
                for month in expected
                if month not in observed
            ]

        if missing_months:

            reasons.append(
                "NONCONSECUTIVE_MONTHS"
            )

        count = len(unique_months)

        results.append({
            "organism": key[0],
            "antibiotic": key[1],
            "context": dict(
                zip(context_fields, key[2:])
            ),
            "record_count": len(observations),
            "observed_months": count,
            "first_month": (
                str(unique_months[0])
                if unique_months else None
            ),
            "last_month": (
                str(unique_months[-1])
                if unique_months else None
            ),
            "missing_months": missing_months,
            "temporal_issues": reasons,
            "forecast_time_screen_passed": (
                not reasons
                and count >= MIN_FORECAST_OBSERVATIONS
            ),
            "anomaly_time_screen_passed": (
                not reasons
                and count >= MIN_ANOMALY_OBSERVATIONS
            ),
            "forecasting_approved": False,
            "anomaly_detection_approved": False,
        })

    return results


def assess_time(data):

    if not isinstance(data, pd.DataFrame):

        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    mapped, mapping_report = map_columns(data)

    assessments = [
        assess_record(row)
        for row in mapped.to_dict(
            orient="records"
        )
    ]

    frequencies = Counter(
        item["frequency"]
        for item in assessments
    )

    if len(frequencies) == 1:

        frequency = next(iter(frequencies))

    elif len(frequencies) > 1:

        frequency = "mixed"

    else:

        frequency = "unknown"

    years = sorted({
        item["year"]
        for item in assessments
        if item["year"] is not None
    })

    year_counts = Counter(
        item["year"]
        for item in assessments
        if item["year"] is not None
    )

    missing_years = []

    if years:

        observed = set(years)

        missing_years = [
            year
            for year in range(
                years[0], years[-1] + 1
            )
            if year not in observed
        ]

    issue_counts = Counter(
        issue
        for item in assessments
        for issue in item["issues"]
    )

    missing_year_records = sum(
        item["year"] is None
        for item in assessments
    )

    affected_records = sum(
        bool(item["issues"])
        for item in assessments
    )

    monthly_groups = assess_monthly_groups(
        mapped,
        assessments
    )

    reasons = []

    if mapped.empty:

        reasons.append("EMPTY_DATASET")

    if missing_year_records:

        reasons.append(
            "MISSING_OR_UNRESOLVED_YEARS"
        )

    if affected_records:

        reasons.append(
            "TEMPORAL_RECORD_ISSUES"
        )

    if frequency == "mixed":

        reasons.append(
            "MIXED_REPORTING_FREQUENCIES"
        )

    if frequency == "unknown":

        reasons.append(
            "REPORTING_FREQUENCY_NOT_ESTABLISHED"
        )

    if frequency != "monthly":

        reasons.append(
            "NOT_A_MONTHLY_DATASET"
        )

    if mapping_report["mapping_status"] == "REVIEW_REQUIRED":

        reasons.append(
            "COLUMN_MAPPING_REQUIRES_REVIEW"
        )

    return {
        "record_count": len(mapped),
        "reporting_frequency": frequency,
        "frequency_counts": dict(
            sorted(frequencies.items())
        ),
        "earliest_year": (
            years[0] if years else None
        ),
        "latest_year": (
            years[-1] if years else None
        ),
        "observed_years": years,
        "distinct_year_count": len(years),
        "year_record_counts": dict(
            sorted(year_counts.items())
        ),
        "missing_years_within_observed_range": (
            missing_years
        ),
        "records_with_missing_or_unresolved_year": (
            missing_year_records
        ),
        "records_with_temporal_issues": (
            affected_records
        ),
        "temporal_issue_counts": dict(
            sorted(issue_counts.items())
        ),
        "monthly_group_count": len(monthly_groups),
        "monthly_group_assessments": monthly_groups,
        "forecast_time_screen_passed_groups": sum(
            item["forecast_time_screen_passed"]
            for item in monthly_groups
        ),
        "anomaly_time_screen_passed_groups": sum(
            item["anomaly_time_screen_passed"]
            for item in monthly_groups
        ),
        "temporal_assessment_status": (
            "REVIEW_REQUIRED"
            if reasons
            else "STRUCTURAL_SCREEN_COMPLETED"
        ),
        "review_reasons": reasons,
        "frequency_inferred_from_years": False,
        "artificial_months_generated": 0,
        "monthly_forecasting_eligible": False,
        "forecasting_approved": False,
        "anomaly_detection_approved": False,
        "analytics_approved": False,
        "production_approved": False,
        "scientific_validation_status": (
            "NOT_ESTABLISHED"
        ),
        "authorization_status": "NOT_EVALUATED",
        "backend_compatibility_verified": False,
        "records_removed": 0,
        "values_modified": 0,
    }
