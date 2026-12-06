import json

import pytest

from agent.data_demo import (
    build_demo_payload,
    build_demo_repository,
)
from agent.data_repository import DatasetRepository
from ml_risk.resistance import (
    calculate_resistance,
    percentage,
    wilson_interval,
)
from ml_risk.antibiogram import calculate_antibiogram


def get_dataset():
    return build_demo_repository().get("integration_demo")


def test_percentage():
    assert percentage(35, 100) == 35.0


def test_invalid_denominator():
    with pytest.raises(ValueError):
        percentage(0, 0)


def test_resistance_count():
    result = calculate_resistance(get_dataset())
    assert result["result_count"] == 6


def test_correct_resistance():
    result = calculate_resistance(get_dataset())

    row = next(
        r for r in result["results"]
        if r["bacteria"] == "Escherichia coli"
        and r["period"] == "2026-01-01"
    )

    assert row["resistance_percentage"] == 25.0
    assert row["intermediate_percentage"] == 5.0
    assert row["susceptibility_percentage"] == 70.0


def test_percentage_sum():
    result = calculate_antibiogram(get_dataset())

    for row in result["results"]:
        total = (
            row["resistance_percentage"]
            + row["intermediate_percentage"]
            + row["susceptibility_percentage"]
        )
        assert total == pytest.approx(100, abs=0.001)


def test_confidence_interval():
    interval = wilson_interval(35, 100)
    assert interval["lower"] < 35
    assert interval["upper"] > 35


def test_confidence_interval_boundaries():
    for count in (0, 100):
        interval = wilson_interval(count, 100)
        assert 0 <= interval["lower"]
        assert interval["upper"] <= 100


def test_small_sample():
    payload = build_demo_payload()
    record = payload["records"][0]

    record.update({
        "tested_count": 10,
        "resistant_count": 3,
        "intermediate_count": 1,
        "susceptible_count": 6,
    })

    payload["records"] = [record]

    dataset = DatasetRepository().ingest(payload)
    result = calculate_resistance(dataset)

    assert result["results"][0]["sample_size_status"] == "small_sample"


def test_antibiogram_count():
    result = calculate_antibiogram(get_dataset())
    assert result["result_count"] == 6


def test_json_compatibility():
    json.dumps(
        calculate_resistance(get_dataset()),
        allow_nan=False,
    )
    json.dumps(
        calculate_antibiogram(get_dataset()),
        allow_nan=False,
    )
