"""Automated tests for the unified data engineering service."""

from copy import deepcopy
import json

import pandas as pd
import pytest

from data_engineering import data_service

from data_engineering.data_service import (
    DATA_SERVICE_VERSION,
    DataService,
    DataServiceError,
)

from agent.data_contract import AMRDataset
from agent.data_repository import DatasetRepository
from agent.data_adapter import DataAdapter


@pytest.fixture
def service():
    return DataService()


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "Bacteria": ["Escherichia coli"] * 4,
        "Antibiotic": ["Amikacin"] * 4,
        "AST_Result": ["R", "S", "I", "R"],
        "Year": [2023, 2023, 2024, 2024],
        "Country": ["Private Test Region"] * 4,
    })


@pytest.fixture
def csv_file(tmp_path, sample_data):
    path = tmp_path / "sample.csv"

    sample_data.to_csv(path, index=False)

    return path


@pytest.fixture
def demo(service):
    return service.get_synthetic_demo()


def test_service_version():
    assert DATA_SERVICE_VERSION == "1.0.0"


def test_service_status(service):
    status = service.get_service_status()

    assert status["service_status"] == "AVAILABLE"

    assert status["supported_formats"] == [
        "csv", "xlsx"
    ]

    assert status["catalog"]["total_sources"] == 6


def test_service_capabilities(service):
    status = service.get_service_status()

    assert status["synthetic_demo_supported"] is True
    assert status["real_data_review_supported"] is True

    assert status["automatic_real_data_ingestion"] is False
    assert status["clinical_use_approved"] is False

    assert (
        status["individual_patient_prediction_eligible"]
        is False
    )


def test_service_status_serialization(service):
    status = service.get_service_status()

    assert json.loads(json.dumps(status)) == status


def test_list_sources(service):
    assert len(service.list_data_sources()) == 6


@pytest.mark.parametrize(
    "source_id",
    [
        "who_glass",
        "icmr_amrsn",
        "ncdc_nars_net",
        "bvbrc",
        "synthetic_demo",
        "user_upload",
    ],
)
def test_get_source(service, source_id):
    assert (
        service.get_data_source(source_id)["source_id"]
        == source_id
    )


def test_unknown_source(service):
    with pytest.raises(KeyError):
        service.get_data_source("unknown")


def test_source_isolation(service):
    source = service.get_data_source("who_glass")

    source["analytics_approved"] = True

    assert (
        service.get_data_source("who_glass")
        ["analytics_approved"]
        is False
    )


def test_dataframe_assessment(service, sample_data):
    report = service.assess_dataframe(sample_data)

    assert report["quality_status"] == "REVIEW_REQUIRED"

    assert report["record_summary"]["input_records"] == 4

    assert report["raw_records_included"] is False


def test_dataframe_preservation(service, sample_data):
    original = sample_data.copy(deep=True)

    service.assess_dataframe(sample_data)

    pd.testing.assert_frame_equal(
        original,
        sample_data,
    )


@pytest.mark.parametrize(
    "value",
    [None, [], {}, "invalid", 123, True],
)
def test_invalid_dataframe(service, value):
    with pytest.raises(TypeError):
        service.assess_dataframe(value)


def test_dataframe_source_impersonation(
    service,
    sample_data,
):
    with pytest.raises(ValueError):
        service.assess_dataframe(
            sample_data,
            source_id="synthetic_demo",
        )


@pytest.mark.parametrize(
    "extension",
    [".csv", ".xlsx"],
)
def test_supported_file_assessment(
    service,
    sample_data,
    tmp_path,
    extension,
):
    path = tmp_path / f"sample{extension}"

    if extension == ".csv":
        sample_data.to_csv(path, index=False)
    else:
        sample_data.to_excel(path, index=False)

    result = service.assess_local_file(path)

    assert (
        result["service_status"]
        == "ASSESSMENT_COMPLETED"
    )

    assert (
        result["quality_report"]["record_summary"]
        ["input_records"] == 4
    )

    assert result["source_integrity_verified"] is True


def test_file_preservation(service, csv_file):
    original = csv_file.read_bytes()

    service.assess_local_file(csv_file)

    assert csv_file.read_bytes() == original


def test_file_provenance(service, csv_file):
    result = service.assess_local_file(
        csv_file,
        source_id="who_glass",
    )

    provenance = result["provenance"]

    assert provenance["source_id"] == "who_glass"

    assert len(provenance["source_sha256"]) == 64

    assert (
        provenance["source_attribution_status"]
        == "DECLARED_NOT_VERIFIED"
    )


def test_file_privacy(service, csv_file):
    result = service.assess_local_file(csv_file)

    serialized = json.dumps(result, allow_nan=False)

    assert "Escherichia coli" not in serialized
    assert "Private Test Region" not in serialized
    assert str(csv_file) not in serialized

    assert result["raw_records_included"] is False


@pytest.mark.parametrize(
    "extension",
    [".pdf", ".exe", ".json", ".txt", ".zip"],
)
def test_unsupported_file_format(
    service,
    tmp_path,
    extension,
):
    path = tmp_path / f"sample{extension}"

    with pytest.raises(DataServiceError):
        service.assess_local_file(path)


def test_missing_file(service, tmp_path):
    with pytest.raises(FileNotFoundError):
        service.assess_local_file(
            tmp_path / "missing.csv"
        )


def test_file_source_impersonation(service, csv_file):
    with pytest.raises(ValueError):
        service.assess_local_file(
            csv_file,
            source_id="synthetic_demo",
        )


def test_pipeline_fingerprint_mismatch(
    service,
    csv_file,
    monkeypatch,
):
    original_process = data_service.process_dataset

    def modified_process(*args, **kwargs):
        mapped, report = original_process(
            *args, **kwargs
        )

        report["source_sha256"] = "0" * 64

        return mapped, report

    monkeypatch.setattr(
        data_service,
        "process_dataset",
        modified_process,
    )

    with pytest.raises(
        DataServiceError,
        match="fingerprint mismatch",
    ):
        service.assess_local_file(csv_file)


def test_file_integrity_failure(
    service,
    csv_file,
    monkeypatch,
):
    monkeypatch.setattr(
        data_service,
        "verify_file_integrity",
        lambda *args: False,
    )

    with pytest.raises(
        DataServiceError,
        match="changed during assessment",
    ):
        service.assess_local_file(csv_file)


def test_file_modified_during_assessment(
    service,
    csv_file,
    monkeypatch,
):
    original_report = data_service.build_quality_report

    def modified_report(*args, **kwargs):
        result = original_report(*args, **kwargs)

        with csv_file.open("ab") as stream:
            stream.write(b"modified\n")

        return result

    monkeypatch.setattr(
        data_service,
        "build_quality_report",
        modified_report,
    )

    with pytest.raises(DataServiceError):
        service.assess_local_file(csv_file)


def test_synthetic_demo_status(demo):
    assert demo["service_status"] == "SYNTHETIC_DEMO_READY"
    assert demo["is_synthetic"] is True


def test_synthetic_payload_contract(demo):
    dataset = AMRDataset.model_validate(
        demo["payload"]
    )

    assert dataset.is_synthetic is True
    assert len(dataset.records) == 6


def test_synthetic_payload_integrity(demo):
    assert demo["payload_integrity_verified"] is True

    assert (
        demo["manifest"]["payload_sha256"]
        == demo["provenance"]["payload_sha256"]
    )


def test_synthetic_record_counts(demo):
    assert (
        len(demo["payload"]["records"])
        == demo["manifest"]["record_count"]
        == demo["provenance"]["record_count"]
        == demo["quality_report"]["record_summary"]
        ["assessed_records"]
        == 6
    )


def test_synthetic_context_consistency(demo):
    assert (
        demo["manifest"]["dataset_context"]
        == demo["provenance"]["dataset_context"]
        == demo["quality_report"]["dataset_context"]
    )


def test_synthetic_package_serialization(demo):
    assert json.loads(
        json.dumps(demo, allow_nan=False)
    ) == demo


def test_synthetic_package_isolation(service):
    first = service.get_synthetic_demo()

    first["payload"]["records"].clear()

    second = service.get_synthetic_demo()

    assert len(second["payload"]["records"]) == 6


def test_synthetic_payload_integrity_failure(
    service,
    monkeypatch,
):
    monkeypatch.setattr(
        data_service,
        "verify_payload_integrity",
        lambda *args: False,
    )

    with pytest.raises(
        DataServiceError,
        match="payload integrity failure",
    ):
        service.get_synthetic_demo()


@pytest.mark.parametrize(
    "field,value,message",
    [
        (
            "payload_sha256",
            "0" * 64,
            "provenance fingerprint mismatch",
        ),
        (
            "dataset_id",
            "incorrect_id",
            "dataset identifier mismatch",
        ),
        (
            "record_count",
            999,
            "record count mismatch",
        ),
        (
            "dataset_context",
            {"specimen": "incorrect"},
            "dataset context mismatch",
        ),
    ],
)
def test_synthetic_provenance_mismatch(
    service,
    monkeypatch,
    field,
    value,
    message,
):
    original = data_service.build_synthetic_provenance

    def modified_provenance():
        result = original()

        result[field] = value

        return result

    monkeypatch.setattr(
        data_service,
        "build_synthetic_provenance",
        modified_provenance,
    )

    with pytest.raises(
        DataServiceError,
        match=message,
    ):
        service.get_synthetic_demo()


def test_synthetic_quality_failure(
    service,
    monkeypatch,
):
    original = data_service.build_synthetic_quality_report

    def modified_quality():
        result = original()

        result["synthetic_payload_candidate"] = False

        return result

    monkeypatch.setattr(
        data_service,
        "build_synthetic_quality_report",
        modified_quality,
    )

    with pytest.raises(
        DataServiceError,
        match="quality safeguards failed",
    ):
        service.get_synthetic_demo()


@pytest.mark.parametrize(
    "field",
    [
        "repository_ingestion_performed",
        "repository_ingestion_approved",
        "analytics_approved",
        "production_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_file_approval_safeguards(
    service,
    csv_file,
    field,
):
    result = service.assess_local_file(csv_file)

    assert result[field] is False


@pytest.mark.parametrize(
    "field",
    [
        "repository_ingestion_performed",
        "repository_ingestion_approved",
        "analytics_approved",
        "production_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_synthetic_approval_safeguards(demo, field):
    assert demo[field] is False


def test_member2_repository_integration(demo):
    repository = DatasetRepository()

    dataset = repository.ingest(
        deepcopy(demo["payload"])
    )

    assert dataset.is_synthetic is True

    assert len(dataset.records) == 6

    assert repository.exists(dataset.dataset_id)


def test_member2_data_adapter_integration(demo):
    repository = DatasetRepository()

    dataset = repository.ingest(
        deepcopy(demo["payload"])
    )

    adapter = DataAdapter(repository)

    response = adapter.get_dataset_summary(
        dataset.dataset_id
    )

    assert response.success is True
    assert response.is_mock is True

    assert response.data["total_records"] == 6

    assert response.data["synthetic"] is True


def test_repository_isolation(demo):
    first = DatasetRepository()
    second = DatasetRepository()

    dataset = first.ingest(
        deepcopy(demo["payload"])
    )

    assert first.exists(dataset.dataset_id)

    assert not second.exists(dataset.dataset_id)