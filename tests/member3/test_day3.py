"""Day 3 integration and validation tests."""

import json

import pytest

from fastapi.testclient import TestClient

from agent.analytics_contract import (
    ANALYTICAL_TOOLS,
    AnalyticsUnavailableError,
)

from agent.data_demo import build_demo_repository
from agent.data_repository import DatasetRepository

from ml_risk.api import create_integrated_app
from ml_risk.demo import build_extended_demo

from ml_risk.handlers import build_ml_handlers
from ml_risk.integration import build_integrated_registry
from ml_risk.query_filter import filter_dataset

from ml_risk.response_budget import (
    limit_response,
    serialized_size,
    MAX_EVIDENCE_CHARACTERS,
)

from ml_risk.dataset_validation import (
    load_dataset,
    audit_dataset,
)

from ml_risk.evaluation import evaluate_forecasts


def extended_repository():
    dataset = build_extended_demo()

    repository = DatasetRepository()

    repository.ingest(
        dataset.model_dump(mode="json")
    )

    return repository, dataset


@pytest.mark.parametrize(
    "tool_name",
    sorted(ANALYTICAL_TOOLS),
)
def test_all_tools_registered(tool_name):
    repository, dataset = extended_repository()

    registry = build_integrated_registry(repository)

    result = registry.execute(
        tool_name,
        dataset_id=dataset.dataset_id,
        question="Analyze resistance",
    )

    assert result.success
    assert result.is_mock is True
    assert result.data["synthetic"] is True


def test_unknown_dataset():
    repository, _ = extended_repository()

    registry = build_integrated_registry(repository)

    result = registry.execute(
        "calculate_resistance",
        dataset_id="missing_dataset",
    )

    assert not result.success


def test_bacteria_filter():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    filtered, scope = filter_dataset(
        dataset,
        "Analyze Escherichia coli",
    )

    assert len(filtered.records) == 3
    assert scope["matched_record_count"] == 3

    assert all(
        row.bacteria == "Escherichia coli"
        for row in filtered.records
    )


def test_abbreviated_bacteria_filter():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    filtered, _ = filter_dataset(
        dataset,
        "Analyze E. coli",
    )

    assert len(filtered.records) == 3


def test_antibiotic_filter():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    filtered, _ = filter_dataset(
        dataset,
        "Analyze Amikacin",
    )

    assert len(filtered.records) == 3

    assert all(
        row.antibiotic == "Amikacin"
        for row in filtered.records
    )


def test_no_filter():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    filtered, scope = filter_dataset(
        dataset,
        "Show all resistance results",
    )

    assert len(filtered.records) == 6
    assert scope["scope"] == "entire_dataset"


def test_unknown_explicit_filter():
    dataset = build_extended_demo()

    with pytest.raises(AnalyticsUnavailableError):
        filter_dataset(
            dataset,
            'bacteria="Unknown organism"',
        )


def test_incompatible_filters():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    with pytest.raises(AnalyticsUnavailableError):
        filter_dataset(
            dataset,
            "Escherichia coli and Amikacin",
        )


def test_filtered_handler():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    result = build_ml_handlers()[
        "calculate_resistance"
    ](
        dataset=dataset,
        question="Escherichia coli",
    )

    assert result["result_count"] == 3

    assert result["query_scope"][
        "matched_record_count"
    ] == 3


def test_response_budget():
    result = {
        "method": "test",
        "result_count": 100,
        "results": [
            {"evidence": "x" * 2000}
            for _ in range(100)
        ],
    }

    limited = limit_response(result)

    assert limited["truncated"]
    assert limited["returned_count"] < 100
    assert limited["returned_count"] > 0

    assert serialized_size(
        limited
    ) <= MAX_EVIDENCE_CHARACTERS


def test_alert_budget_consistency():
    rows = [
        {"explanation": "x" * 2000}
        for _ in range(100)
    ]

    result = limit_response({
        "method": "test",
        "result_count": 100,
        "alert_count": 100,
        "results": rows,
        "alerts": rows,
    })

    assert result["results"] == result["alerts"]
    assert result["alert_count"] == 100
    assert result["truncated"]


def test_dataset_audit():
    dataset = build_extended_demo()

    result = audit_dataset(dataset)

    assert result["record_count"] == 8
    assert result["structural_validation"] == "passed"
    assert result["synthetic"] is True
    assert not result["source_authenticity_verified"]


def test_dataset_json_loading(tmp_path):
    dataset = build_extended_demo()

    path = tmp_path / "dataset.json"

    path.write_text(
        dataset.model_dump_json(),
        encoding="utf-8",
    )

    loaded = load_dataset(path)

    assert loaded == dataset


def test_invalid_counts_rejected(tmp_path):
    dataset = build_extended_demo()

    payload = dataset.model_dump(mode="json")

    payload["records"][0]["resistant_count"] = 999

    path = tmp_path / "invalid.json"

    path.write_text(
        json.dumps(payload),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_dataset(path)


def test_independent_forecast_evaluation():
    dataset = build_extended_demo()

    report = evaluate_forecasts(dataset)

    assert report["evaluated_group_count"] == 1
    assert report["holdout_mae_pp"] >= 0
    assert report["holdout_rmse_pp"] >= 0

    row = report["results"][0]

    assert row["training_period_count"] == 7
    assert row["holdout_period"] == "2026-08-01"


def test_evaluation_insufficient_history():
    dataset = build_demo_repository().get(
        "integration_demo"
    )

    report = evaluate_forecasts(dataset)

    assert report["evaluated_group_count"] == 0
    assert report["holdout_mae_pp"] is None


def test_api_capabilities():
    repository, _ = extended_repository()

    client = TestClient(
        create_integrated_app(
            repository=repository
        )
    )

    response = client.get(
        "/api/agent/capabilities"
    )

    assert response.status_code == 200

    assert set(
        response.json()[
            "connected_analytical_tools"
        ]
    ) == set(ANALYTICAL_TOOLS)


def test_api_datasets():
    repository, _ = extended_repository()

    client = TestClient(
        create_integrated_app(
            repository=repository
        )
    )

    response = client.get(
        "/api/agent/datasets"
    )

    assert response.status_code == 200
    assert len(response.json()["datasets"]) == 1


def test_api_dataset_summary():
    repository, dataset = extended_repository()

    client = TestClient(
        create_integrated_app(
            repository=repository
        )
    )

    response = client.get(
        "/api/agent/datasets/"
        + dataset.dataset_id
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_api_missing_dataset():
    repository, _ = extended_repository()

    client = TestClient(
        create_integrated_app(
            repository=repository
        )
    )

    response = client.get(
        "/api/agent/datasets/missing"
    )

    assert response.status_code == 404


def test_json_serialization():
    dataset = build_extended_demo()

    for handler in build_ml_handlers().values():
        result = handler(dataset=dataset)

        json.dumps(
            result,
            allow_nan=False,
        )
