import json

import pytest

from agent.data_demo import (
    build_demo_payload,
    build_demo_repository,
)
from agent.data_repository import DatasetRepository
from ml_risk.trend_analysis import analyze_trends


def get_dataset():
    return build_demo_repository().get("integration_demo")


def test_group_count():
    assert analyze_trends(get_dataset())["result_count"] == 2


def test_increasing_trend():
    rows = analyze_trends(get_dataset())["results"]

    assert all(
        r["direction"] == "increasing"
        for r in rows
    )


def test_change_percentage_points():
    rows = analyze_trends(get_dataset())["results"]

    assert all(
        r["change_percentage_points"] == 10.0
        for r in rows
    )


def test_positive_slope():
    rows = analyze_trends(get_dataset())["results"]

    assert all(
        r["slope_pp_per_year"] > 0
        for r in rows
    )


def test_consecutive_changes():
    rows = analyze_trends(get_dataset())["results"]

    for row in rows:
        assert len(row["consecutive_changes"]) == 2
        for change in row["consecutive_changes"]:
            assert change["change_percentage_points"] == 5.0


def test_single_period():
    payload = build_demo_payload()
    payload["records"] = [payload["records"][0]]

    dataset = DatasetRepository().ingest(payload)

    assert analyze_trends(dataset)["results"][0][
        "status"
    ] == "insufficient_data"


def test_unknown_ast_standard():
    payload = build_demo_payload()

    for record in payload["records"]:
        record["ast_standard"] = "Unknown"

    dataset = DatasetRepository().ingest(payload)

    assert all(
        r["status"] == "insufficient_data"
        for r in analyze_trends(dataset)["results"]
    )


def test_small_sample():
    payload = build_demo_payload()

    for record in payload["records"]:
        record.update({
            "tested_count": 10,
            "resistant_count": 3,
            "intermediate_count": 1,
            "susceptible_count": 6,
        })

    dataset = DatasetRepository().ingest(payload)

    assert all(
        r["status"] == "insufficient_data"
        for r in analyze_trends(dataset)["results"]
    )


@pytest.mark.parametrize(
    "counts,expected",
    [
        ([40, 30, 20], "decreasing"),
        ([30, 30, 30], "stable"),
        ([20, 30, 40], "increasing"),
    ],
)
def test_trend_directions(counts, expected):
    payload = build_demo_payload()

    for record in payload["records"]:
        month = int(record["period"][5:7])
        resistant = counts[month - 1]

        record["resistant_count"] = resistant
        record["susceptible_count"] = 95 - resistant

    dataset = DatasetRepository().ingest(payload)

    assert all(
        r["direction"] == expected
        for r in analyze_trends(dataset)["results"]
    )


def test_json_compatibility():
    json.dumps(
        analyze_trends(get_dataset()),
        allow_nan=False,
    )
