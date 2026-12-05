"""Automated tests for conservative AMR temporal assessment."""

from datetime import date

import pandas as pd
import pytest

from data_engineering.time_assessment import (
    normalize_frequency,
    parse_year,
    parse_date,
    parse_month,
    assess_record,
    assess_time,
)


BASE = {
    "organism": "Escherichia coli",
    "antibiotic": "Amikacin",
    "source_id": "SYNTHETIC_SOURCE",
    "laboratory_id": "SYNTHETIC_LAB",
    "country": "India",
    "specimen_type": "Blood",
}


def make_monthly(months, **extra):

    return pd.DataFrame([
        {
            **BASE,
            "reporting_frequency": "monthly",
            "reporting_period": month,
            "number_tested": 100,
            "number_resistant": 40,
            **extra,
        }
        for month in months
    ])


@pytest.mark.parametrize(
    "value,expected",
    [
        ("daily", "daily"),
        ("weekly", "weekly"),
        ("monthly", "monthly"),
        ("quarterly", "quarterly"),
        ("semiannual", "semiannual"),
        ("annual", "annual"),
        ("irregular", "irregular"),
        (" MONTHLY ", "monthly"),
        ("YEARLY", "annual"),
        ("half-yearly", "semiannual"),
        ("semi-annual", "semiannual"),
        ("invalid", "unknown"),
        ("", "unknown"),
        (None, "unknown"),
    ]
)
def test_frequency_normalization(value, expected):

    assert normalize_frequency(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (2020, 2020),
        ("2020", 2020),
        ("2020.0", 2020),
        (" 2020 ", 2020),
        ("1900", 1900),
        (str(date.today().year), date.today().year),
    ]
)
def test_valid_year(value, expected):

    assert parse_year(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        None,
        "abc",
        "20",
        "1899",
        "2020.5",
        "2020-01",
        str(date.today().year + 1),
    ]
)
def test_invalid_year(value):

    assert parse_year(value) is None


@pytest.mark.parametrize(
    "value,expected",
    [
        ("2020-02-29", date(2020, 2, 29)),
        ("2024-01-01", date(2024, 1, 1)),
        ("2023-12-31", date(2023, 12, 31)),
    ]
)
def test_valid_date(value, expected):

    assert parse_date(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        None,
        "2023-02-29",
        "2024-13-01",
        "2024-01-32",
        "01/02/2024",
        "2024",
        "2024-01",
        "2999-01-01",
    ]
)
def test_invalid_date(value):

    assert parse_date(value) is None


@pytest.mark.parametrize(
    "value",
    [
        "2020-01",
        "2020-12",
        "2024-02",
    ]
)
def test_valid_month(value):

    assert str(parse_month(value)) == value


@pytest.mark.parametrize(
    "value",
    [
        "",
        None,
        "2024",
        "2024-00",
        "2024-13",
        "2024-1",
        "2024-01-01",
        "1899-12",
        "2999-01",
    ]
)
def test_invalid_month(value):

    assert parse_month(value) is None


@pytest.mark.parametrize(
    "record,expected_issue",
    [
        (
            {"reporting_frequency": "invalid"},
            "UNKNOWN_REPORTING_FREQUENCY",
        ),
        (
            {"reporting_year": "abc"},
            "INVALID_YEAR:reporting_year",
        ),
        (
            {"collection_year": "1899"},
            "INVALID_YEAR:collection_year",
        ),
        (
            {"collection_date": "2023-02-29"},
            "INVALID_DATE:collection_date",
        ),
        (
            {
                "period_start": "2024-12-31",
                "period_end": "2024-01-01",
            },
            "REVERSED_REPORTING_PERIOD",
        ),
        (
            {"period_start": "2024-01-01"},
            "INCOMPLETE_REPORTING_PERIOD",
        ),
        (
            {
                "reporting_year": 2023,
                "collection_year": 2024,
            },
            "CONFLICTING_TEMPORAL_YEARS",
        ),
        (
            {
                "reporting_frequency": "monthly",
                "reporting_period": "2024",
            },
            "YEAR_ONLY_MONTHLY_PERIOD",
        ),
        (
            {
                "reporting_frequency": "annual",
                "reporting_period": "2024-01",
            },
            "MONTH_FREQUENCY_CONFLICT",
        ),
        (
            {
                "reporting_frequency": "annual",
                "reporting_period_id": "2024-H1",
            },
            "REPORTING_PERIOD_FREQUENCY_CONFLICT",
        ),
        (
            {
                "reporting_frequency": "monthly",
                "reporting_period": "invalid",
            },
            "INVALID_MONTHLY_PERIOD",
        ),
        (
            {"reporting_frequency": "monthly"},
            "MONTHLY_PERIOD_NOT_ESTABLISHED",
        ),
        (
            {
                "reporting_frequency": "monthly",
                "month": "2024-01",
                "reporting_period": "2024-02",
            },
            "CONFLICTING_MONTH_FIELDS",
        ),
    ]
)
def test_temporal_record_issues(record, expected_issue):

    result = assess_record(record)

    assert expected_issue in result["issues"]


def test_annual_coverage():

    data = pd.DataFrame([
        {
            **BASE,
            "reporting_frequency": "annual",
            "reporting_year": year,
        }
        for year in [2020, 2021, 2023, 2024]
    ])

    result = assess_time(data)

    assert result["reporting_frequency"] == "annual"
    assert result["earliest_year"] == 2020
    assert result["latest_year"] == 2024
    assert result["distinct_year_count"] == 4

    assert result[
        "missing_years_within_observed_range"
    ] == [2022]

    assert result["monthly_group_count"] == 0
    assert result["monthly_forecasting_eligible"] is False


def test_irregular_collection_years():

    data = pd.DataFrame([
        {
            **BASE,
            "reporting_frequency": "irregular",
            "collection_year": year,
        }
        for year in [2004, 2007, None, 2022]
    ])

    result = assess_time(data)

    assert result["reporting_frequency"] == "irregular"

    assert result["observed_years"] == [
        2004, 2007, 2022
    ]

    assert result[
        "records_with_missing_or_unresolved_year"
    ] == 1

    assert result["monthly_group_count"] == 0


def test_semiannual_period():

    data = pd.DataFrame([{
        **BASE,
        "reporting_frequency": "semiannual",
        "reporting_year": 2024,
        "reporting_period_id": "2024-H1",
        "period_start": "2024-01-01",
        "period_end": "2024-06-30",
    }])

    result = assess_time(data)

    assert result["reporting_frequency"] == "semiannual"
    assert result["observed_years"] == [2024]
    assert result["records_with_temporal_issues"] == 0
    assert result["monthly_group_count"] == 0


def test_mixed_frequencies():

    data = pd.DataFrame([
        {
            **BASE,
            "reporting_frequency": "annual",
            "reporting_year": 2023,
        },
        {
            **BASE,
            "reporting_frequency": "semiannual",
            "reporting_year": 2024,
        },
    ])

    result = assess_time(data)

    assert result["reporting_frequency"] == "mixed"

    assert "MIXED_REPORTING_FREQUENCIES" in (
        result["review_reasons"]
    )

    assert result["forecasting_approved"] is False


@pytest.mark.parametrize(
    "count,forecast_pass,anomaly_pass",
    [
        (1, False, False),
        (4, False, False),
        (5, False, True),
        (6, True, True),
        (7, True, True),
    ]
)
def test_monthly_observation_minimums(
    count,
    forecast_pass,
    anomaly_pass,
):

    months = [
        str(month)
        for month in pd.period_range(
            "2024-01",
            periods=count,
            freq="M"
        )
    ]

    result = assess_time(make_monthly(months))

    assert result["monthly_group_count"] == 1

    group = result["monthly_group_assessments"][0]

    assert group["observed_months"] == count

    assert group[
        "forecast_time_screen_passed"
    ] is forecast_pass

    assert group[
        "anomaly_time_screen_passed"
    ] is anomaly_pass

    assert group["forecasting_approved"] is False
    assert group["anomaly_detection_approved"] is False


def test_missing_month():

    data = make_monthly([
        "2024-01",
        "2024-02",
        "2024-04",
        "2024-05",
        "2024-06",
        "2024-07",
    ])

    result = assess_time(data)

    group = result["monthly_group_assessments"][0]

    assert group["missing_months"] == ["2024-03"]

    assert "NONCONSECUTIVE_MONTHS" in (
        group["temporal_issues"]
    )

    assert group["forecast_time_screen_passed"] is False
    assert group["anomaly_time_screen_passed"] is False


def test_duplicate_month():

    data = make_monthly([
        "2024-01",
        "2024-01",
        "2024-02",
        "2024-03",
        "2024-04",
        "2024-05",
        "2024-06",
    ])

    result = assess_time(data)

    group = result["monthly_group_assessments"][0]

    assert group["observed_months"] == 6

    assert "DUPLICATE_MONTHLY_OBSERVATIONS" in (
        group["temporal_issues"]
    )

    assert group["forecast_time_screen_passed"] is False


def test_missing_monthly_period():

    data = make_monthly([
        "2024-01",
        "",
        "2024-03",
    ])

    result = assess_time(data)

    group = result["monthly_group_assessments"][0]

    assert "MISSING_MONTHLY_PERIODS" in (
        group["temporal_issues"]
    )

    assert group["forecast_time_screen_passed"] is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_id", "SECOND_SOURCE"),
        ("laboratory_id", "SECOND_LAB"),
        ("specimen_type", "Urine"),
        ("organism", "Klebsiella pneumoniae"),
        ("antibiotic", "Meropenem"),
    ]
)
def test_separate_monthly_contexts(field, value):

    first = make_monthly([
        "2024-01",
        "2024-02",
        "2024-03",
    ])

    second = make_monthly([
        "2024-04",
        "2024-05",
        "2024-06",
    ])

    second[field] = value

    result = assess_time(
        pd.concat(
            [first, second],
            ignore_index=True
        )
    )

    assert result["monthly_group_count"] == 2

    assert result[
        "forecast_time_screen_passed_groups"
    ] == 0


def test_frequency_not_inferred_from_years():

    data = pd.DataFrame([
        {**BASE, "reporting_year": year}
        for year in range(2020, 2025)
    ])

    result = assess_time(data)

    assert result["reporting_frequency"] == "unknown"
    assert result["frequency_inferred_from_years"] is False
    assert result["artificial_months_generated"] == 0


def test_annual_not_converted_to_monthly():

    data = pd.DataFrame([
        {
            **BASE,
            "reporting_frequency": "annual",
            "reporting_year": year,
        }
        for year in range(2018, 2024)
    ])

    result = assess_time(data)

    assert result["distinct_year_count"] == 6
    assert result["monthly_group_count"] == 0
    assert result["artificial_months_generated"] == 0
    assert result["forecasting_approved"] is False


def test_empty_dataset():

    result = assess_time(pd.DataFrame())

    assert result["record_count"] == 0
    assert result["reporting_frequency"] == "unknown"
    assert result["earliest_year"] is None
    assert result["latest_year"] is None
    assert result["monthly_group_count"] == 0


def test_invalid_input():

    with pytest.raises(TypeError):

        assess_time([{"reporting_year": 2024}])


def test_original_data_unchanged():

    data = make_monthly([
        "2024-01",
        "2024-02",
        "2024-03",
    ])

    original = data.copy(deep=True)

    result = assess_time(data)

    pd.testing.assert_frame_equal(
        original,
        data
    )

    assert result["records_removed"] == 0
    assert result["values_modified"] == 0


def test_approval_safeguards():

    data = make_monthly([
        "2024-01",
        "2024-02",
        "2024-03",
        "2024-04",
        "2024-05",
        "2024-06",
    ])

    result = assess_time(data)

    assert result[
        "forecast_time_screen_passed_groups"
    ] == 1

    for field in [
        "monthly_forecasting_eligible",
        "forecasting_approved",
        "anomaly_detection_approved",
        "analytics_approved",
        "production_approved",
        "backend_compatibility_verified",
    ]:

        assert result[field] is False

    assert result["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )

    assert result["authorization_status"] == (
        "NOT_EVALUATED"
    )
