"""Tests for synthetic payload generation and repository compatibility."""

from copy import deepcopy
from hashlib import sha256
import json

import pandas as pd
import pytest

from agent.data_contract import AMRDataset
from agent.data_repository import DatasetRepository
from agent.data_adapter import DataAdapter

from data_engineering import payload_builder
from data_engineering.payload_builder import (
    generate_synthetic_demo,
    build_synthetic_demo_payload,
    PayloadBuildError,
)


@pytest.fixture
def result():
    return build_synthetic_demo_payload()


def fingerprint(payload):
    canonical = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )

    return sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def test_synthetic_generator():
    data, metadata = generate_synthetic_demo()

    assert isinstance(data, pd.DataFrame)
    assert len(data) == 6
    assert metadata["is_synthetic"] is True
    assert metadata["counts_are_exact"] is True


def test_generated_counts():
    data, _ = generate_synthetic_demo()

    totals = (
        data["number_resistant"]
        + data["number_intermediate"]
        + data["number_susceptible"]
    )

    assert (totals == data["number_tested"]).all()


def test_payload_status(result):
    assert (
        result["payload_status"]
        == "SYNTHETIC_PAYLOAD_VALIDATED"
    )


def test_agent_contract(result):
    dataset = AMRDataset.model_validate(
        result["payload"]
    )

    assert dataset.is_synthetic is True
    assert len(dataset.records) == 6


def test_default_dataset_id(result):
    assert (
        result["payload"]["dataset_id"]
        == "member1_synthetic_demo"
    )


def test_custom_dataset_id():
    result = build_synthetic_demo_payload(
        dataset_id="member1_demo_test"
    )

    assert (
        result["payload"]["dataset_id"]
        == "member1_demo_test"
    )

    assert (
        result["manifest"]["dataset_id"]
        == "member1_demo_test"
    )


@pytest.mark.parametrize(
    "dataset_id",
    [
        "",
        "invalid id",
        "../dataset",
        "invalid/id",
        "a" * 129,
        None,
        123,
    ],
)
def test_invalid_dataset_id(dataset_id):
    with pytest.raises(ValueError):
        build_synthetic_demo_payload(
            dataset_id=dataset_id
        )


def test_payload_hash(result):
    assert (
        fingerprint(result["payload"])
        == result["manifest"]["payload_sha256"]
    )


def test_deterministic_payload():
    first = build_synthetic_demo_payload()
    second = build_synthetic_demo_payload()

    assert first == second


def test_modified_payload_hash(result):
    modified = deepcopy(result["payload"])

    modified["records"][0]["resistant_count"] += 1

    assert (
        fingerprint(modified)
        != result["manifest"]["payload_sha256"]
    )


def test_manifest_context(result):
    assert result["manifest"]["dataset_context"] == {
        "specimen": "blood",
        "reporting_frequency": "monthly",
        "population_scope": "synthetic surveillance population",
    }


def test_manifest_record_count(result):
    assert (
        result["manifest"]["record_count"]
        == len(result["payload"]["records"])
    )


def test_synthetic_origin(result):
    assert (
        result["manifest"]["data_origin"]
        == "internally_generated_demo"
    )


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_approval_safeguards(result, field):
    assert result["manifest"][field] is False


def test_scientific_validation_not_assumed(result):
    manifest = result["manifest"]

    assert (
        manifest["scientific_validation_status"]
        == "NOT_ESTABLISHED"
    )

    assert (
        manifest["authorization_status"]
        == "NOT_EVALUATED"
    )


def test_no_arbitrary_dataset_input():
    with pytest.raises(TypeError):
        build_synthetic_demo_payload(
            data=pd.DataFrame()
        )


def test_guard_blocks_invalid_data(monkeypatch):
    data, metadata = generate_synthetic_demo()

    data.loc[0, "number_resistant"] = 999

    monkeypatch.setattr(
        payload_builder,
        "generate_synthetic_demo",
        lambda: (data, metadata),
    )

    with pytest.raises(PayloadBuildError):
        build_synthetic_demo_payload()


def test_guard_blocks_real_data_declaration(monkeypatch):
    data, metadata = generate_synthetic_demo()

    metadata["is_synthetic"] = False

    monkeypatch.setattr(
        payload_builder,
        "generate_synthetic_demo",
        lambda: (data, metadata),
    )

    with pytest.raises(PayloadBuildError):
        build_synthetic_demo_payload()


def test_repository_ingestion(result):
    # Isolated synthetic test repository only.
    repository = DatasetRepository()

    dataset = repository.ingest(
        result["payload"]
    )

    assert repository.exists(dataset.dataset_id)
    assert dataset.is_synthetic is True
    assert len(dataset.records) == 6


def test_repository_retrieval(result):
    repository = DatasetRepository()

    repository.ingest(result["payload"])

    dataset = repository.get(
        "member1_synthetic_demo"
    )

    assert dataset.is_synthetic is True
    assert len(dataset.records) == 6


def test_repository_duplicate_rejection(result):
    repository = DatasetRepository()

    repository.ingest(result["payload"])

    with pytest.raises(ValueError):
        repository.ingest(result["payload"])


def test_repository_rejects_invalid_counts(result):
    repository = DatasetRepository()

    payload = deepcopy(result["payload"])

    payload["records"][0]["resistant_count"] = 999

    with pytest.raises(ValueError):
        repository.ingest(payload)

    assert repository.list_datasets() == []


def test_repository_rejects_duplicate_records(result):
    repository = DatasetRepository()

    payload = deepcopy(result["payload"])

    payload["records"].append(
        deepcopy(payload["records"][0])
    )

    with pytest.raises(ValueError):
        repository.ingest(payload)


def test_agent_data_adapter(result):
    repository = DatasetRepository()

    repository.ingest(result["payload"])

    adapter = DataAdapter(repository)

    response = adapter.get_dataset_summary(
        "member1_synthetic_demo"
    )

    assert response.success is True
    assert response.is_mock is True
    assert response.data["synthetic"] is True
    assert response.data["total_records"] == 6

    assert response.data["bacteria"] == [
        "Escherichia coli"
    ]

    assert response.data["antibiotics"] == [
        "Amikacin"
    ]

    assert response.data["period_start"] == "2023-01-01"
    assert response.data["period_end"] == "2023-06-01"

    assert (
        "Synthetic demonstration data only."
        in response.data["limitations"]
    )


def test_repository_isolation(result):
    first = DatasetRepository()
    second = DatasetRepository()

    first.ingest(result["payload"])

    assert len(first.list_datasets()) == 1
    assert second.list_datasets() == []


def test_payload_preserved_after_ingestion(result):
    original = deepcopy(result)

    repository = DatasetRepository()

    repository.ingest(result["payload"])

    assert result == original