"""Automated tests for dataset provenance and integrity."""

from copy import deepcopy
from datetime import datetime, timedelta
from hashlib import sha256
import json

import pytest

from data_engineering import provenance

from data_engineering.provenance import (
    PROVENANCE_VERSION,
    fingerprint_file,
    fingerprint_payload,
    validate_fingerprint,
    verify_file_integrity,
    verify_payload_integrity,
    build_file_provenance,
    build_synthetic_provenance,
)

from data_engineering.payload_builder import (
    build_synthetic_demo_payload,
)


@pytest.fixture
def sample_file(tmp_path):
    path = tmp_path / "sample.csv"

    path.write_bytes(
        b"organism,antibiotic,ast_result\n"
        b"Synthetic organism,Amikacin,R\n"
    )

    return path


@pytest.fixture
def demo():
    return build_synthetic_demo_payload()


def test_provenance_version():
    assert PROVENANCE_VERSION == "1.0.0"


def test_file_fingerprint(sample_file):
    result = fingerprint_file(sample_file)

    assert result["algorithm"] == "SHA256"

    assert result["sha256"] == sha256(
        sample_file.read_bytes()
    ).hexdigest()

    assert len(result["sha256"]) == 64


def test_file_size(sample_file):
    assert (
        fingerprint_file(sample_file)["size_bytes"]
        == sample_file.stat().st_size
    )


def test_file_preservation(sample_file):
    original = sample_file.read_bytes()

    fingerprint_file(sample_file)

    assert sample_file.read_bytes() == original


def test_deterministic_file_fingerprint(sample_file):
    assert (
        fingerprint_file(sample_file)
        == fingerprint_file(sample_file)
    )


def test_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_bytes(b"")

    result = fingerprint_file(path)

    assert result["size_bytes"] == 0
    assert result["sha256"] == sha256(b"").hexdigest()


def test_large_file(tmp_path):
    path = tmp_path / "large.bin"

    content = b"synthetic-test" * 200000

    path.write_bytes(content)

    result = fingerprint_file(path)

    assert result["size_bytes"] == len(content)
    assert result["sha256"] == sha256(content).hexdigest()


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        fingerprint_file(tmp_path / "missing.csv")


def test_directory_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        fingerprint_file(tmp_path)


def test_valid_file_integrity(sample_file):
    expected = fingerprint_file(sample_file)["sha256"]

    assert verify_file_integrity(
        sample_file, expected
    ) is True


def test_modified_file_detected(sample_file):
    expected = fingerprint_file(sample_file)["sha256"]

    sample_file.write_bytes(b"modified content")

    assert verify_file_integrity(
        sample_file, expected
    ) is False


def test_same_size_modification_detected(tmp_path):
    path = tmp_path / "same_size.txt"

    path.write_bytes(b"ABC")
    expected = fingerprint_file(path)["sha256"]

    path.write_bytes(b"XYZ")

    assert verify_file_integrity(
        path, expected
    ) is False


def test_wrong_file_fingerprint(sample_file):
    assert verify_file_integrity(
        sample_file, "0" * 64
    ) is False


def test_uppercase_file_fingerprint(sample_file):
    expected = fingerprint_file(
        sample_file
    )["sha256"].upper()

    assert verify_file_integrity(
        sample_file, expected
    ) is True


@pytest.mark.parametrize(
    "value",
    [
        "a" * 64,
        "A" * 64,
        "0123456789abcdef" * 4,
    ],
)
def test_valid_fingerprint_format(value):
    assert validate_fingerprint(value) == value.lower()


@pytest.mark.parametrize(
    "value",
    [
        "",
        "a" * 63,
        "a" * 65,
        "z" * 64,
        " " * 64,
        "invalid",
    ],
)
def test_invalid_fingerprint_format(value):
    with pytest.raises(ValueError):
        validate_fingerprint(value)


@pytest.mark.parametrize(
    "value",
    [None, 123, True, [], {}],
)
def test_invalid_fingerprint_type(value):
    with pytest.raises(TypeError):
        validate_fingerprint(value)


def test_payload_fingerprint(demo):
    assert (
        fingerprint_payload(demo["payload"])
        == demo["manifest"]["payload_sha256"]
    )


def test_payload_key_order_independence():
    first = {"a": 1, "b": 2}
    second = {"b": 2, "a": 1}

    assert (
        fingerprint_payload(first)
        == fingerprint_payload(second)
    )


def test_payload_list_order_matters():
    assert (
        fingerprint_payload({"records": [1, 2]})
        != fingerprint_payload({"records": [2, 1]})
    )


def test_unicode_payload():
    payload = {"location": "Synthetic Unicode \u00e9"}

    assert len(fingerprint_payload(payload)) == 64


@pytest.mark.parametrize(
    "payload",
    [None, [], "invalid", 123, True],
)
def test_invalid_payload_type(payload):
    with pytest.raises(TypeError):
        fingerprint_payload(payload)


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_nonfinite_payload_rejected(value):
    with pytest.raises(ValueError):
        fingerprint_payload({"value": value})


def test_valid_payload_integrity(demo):
    assert verify_payload_integrity(
        demo["payload"],
        demo["manifest"]["payload_sha256"],
    ) is True


def test_modified_payload_detected(demo):
    modified = deepcopy(demo["payload"])

    modified["records"][0]["resistant_count"] += 1

    assert verify_payload_integrity(
        modified,
        demo["manifest"]["payload_sha256"],
    ) is False


def test_payload_preservation(demo):
    original = deepcopy(demo["payload"])

    fingerprint_payload(demo["payload"])

    assert demo["payload"] == original


@pytest.mark.parametrize(
    "source_id",
    [
        "who_glass",
        "icmr_amrsn",
        "ncdc_nars_net",
        "bvbrc",
        "user_upload",
    ],
)
def test_file_provenance_sources(sample_file, source_id):
    result = build_file_provenance(
        sample_file,
        source_id=source_id,
    )

    assert result["source_id"] == source_id

    assert (
        result["source_attribution_status"]
        == "DECLARED_NOT_VERIFIED"
    )

    assert (
        result["source_sha256"]
        == fingerprint_file(sample_file)["sha256"]
    )


def test_unknown_provenance_source(sample_file):
    with pytest.raises(KeyError):
        build_file_provenance(
            sample_file,
            source_id="unknown",
        )


def test_synthetic_source_file_rejected(sample_file):
    with pytest.raises(ValueError):
        build_file_provenance(
            sample_file,
            source_id="synthetic_demo",
        )


def test_file_provenance_integrity_status(sample_file):
    result = build_file_provenance(
        sample_file,
        source_id="user_upload",
    )

    assert (
        result["integrity_status"]
        == "FINGERPRINT_RECORDED"
    )

    assert result["synthetic_status"] == "NOT_ESTABLISHED"


def test_file_provenance_privacy(sample_file):
    result = build_file_provenance(
        sample_file,
        source_id="user_upload",
    )

    serialized = json.dumps(result)

    assert "file_path" not in result
    assert "raw_data" not in result
    assert "records" not in result
    assert sample_file.name not in serialized
    assert str(sample_file) not in serialized


def test_file_provenance_timestamp(sample_file):
    result = build_file_provenance(
        sample_file,
        source_id="user_upload",
    )

    timestamp = datetime.fromisoformat(
        result["created_at_utc"]
    )

    assert timestamp.utcoffset() == timedelta(0)


def test_synthetic_provenance(demo):
    result = build_synthetic_provenance()

    assert result["source_id"] == "synthetic_demo"
    assert result["is_synthetic"] is True
    assert result["record_count"] == 6

    assert (
        result["dataset_id"]
        == demo["payload"]["dataset_id"]
    )

    assert (
        result["payload_sha256"]
        == demo["manifest"]["payload_sha256"]
    )

    assert (
        result["integrity_status"]
        == "PAYLOAD_FINGERPRINT_MATCHED"
    )


def test_synthetic_context_preserved(demo):
    result = build_synthetic_provenance()

    assert (
        result["dataset_context"]
        == demo["manifest"]["dataset_context"]
    )


def test_synthetic_origin():
    result = build_synthetic_provenance()

    assert (
        result["data_origin"]
        == "internally_generated_demo"
    )

    assert (
        result["source_attribution_status"]
        == "INTERNAL_GENERATOR"
    )


def test_synthetic_integrity_failure(monkeypatch, demo):
    demo["payload"]["records"][0]["resistant_count"] += 1

    monkeypatch.setattr(
        provenance,
        "build_synthetic_demo_payload",
        lambda: demo,
    )

    with pytest.raises(ValueError):
        build_synthetic_provenance()


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_file_approval_safeguards(sample_file, field):
    result = build_file_provenance(
        sample_file,
        source_id="user_upload",
    )

    assert result[field] is False


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_synthetic_approval_safeguards(field):
    assert build_synthetic_provenance()[field] is False


def test_validation_and_authorization_not_assumed(sample_file):
    results = [
        build_file_provenance(
            sample_file,
            source_id="user_upload",
        ),
        build_synthetic_provenance(),
    ]

    for result in results:
        assert (
            result["scientific_validation_status"]
            == "NOT_ESTABLISHED"
        )

        assert (
            result["authorization_status"]
            == "NOT_EVALUATED"
        )


def test_file_manifest_serialization(sample_file):
    result = build_file_provenance(
        sample_file,
        source_id="user_upload",
    )

    assert json.loads(json.dumps(result)) == result


def test_synthetic_manifest_serialization():
    result = build_synthetic_provenance()

    assert json.loads(json.dumps(result)) == result


def test_synthetic_manifest_isolation():
    first = build_synthetic_provenance()

    first["dataset_context"]["specimen"] = "modified"

    second = build_synthetic_provenance()

    assert second["dataset_context"]["specimen"] == "blood"