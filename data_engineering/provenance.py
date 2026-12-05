"""Dataset provenance and integrity verification."""

from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
import json
import re

from data_engineering.dataset_catalog import get_source
from data_engineering.payload_builder import (
    build_synthetic_demo_payload,
)


PROVENANCE_VERSION = "1.0.0"


def fingerprint_file(file_path):
    """Calculate a SHA256 fingerprint without modifying a file."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError("Dataset file not found.")

    digest = sha256()

    with path.open("rb") as stream:
        before = stream.seek(0, 2)
        stream.seek(0)

        total_bytes = 0

        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)
            total_bytes += len(chunk)

        after = stream.seek(0, 2)

    if before != after or total_bytes != before:
        raise ValueError(
            "File size changed during fingerprinting."
        )

    return {
        "algorithm": "SHA256",
        "sha256": digest.hexdigest(),
        "size_bytes": total_bytes,
    }


def fingerprint_payload(payload):
    """Calculate a deterministic JSON payload fingerprint."""

    if not isinstance(payload, dict):
        raise TypeError("Payload must be a dictionary.")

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


def validate_fingerprint(expected):
    """Validate a SHA256 hexadecimal fingerprint."""

    if not isinstance(expected, str):
        raise TypeError("Fingerprint must be text.")

    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("Invalid SHA256 fingerprint.")

    return expected.lower()


def verify_file_integrity(file_path, expected_sha256):
    """Compare current file contents with an expected fingerprint."""

    expected = validate_fingerprint(expected_sha256)

    actual = fingerprint_file(file_path)["sha256"]

    return compare_digest(actual, expected)


def verify_payload_integrity(payload, expected_sha256):
    """Compare a payload with an expected fingerprint."""

    expected = validate_fingerprint(expected_sha256)

    actual = fingerprint_payload(payload)

    return compare_digest(actual, expected)


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


def build_file_provenance(file_path, *, source_id):
    """Create an internal provenance manifest for a local file.

    Source attribution remains a declaration, not verified origin.
    """

    source = get_source(source_id)

    if source["is_synthetic"]:
        raise ValueError(
            "Use the internal synthetic provenance builder."
        )

    fingerprint = fingerprint_file(file_path)

    return {
        "provenance_version": PROVENANCE_VERSION,
        "created_at_utc": _timestamp(),
        "source_id": source["source_id"],
        "source_name": source["name"],
        "evidence_type": source["evidence_type"],
        "data_origin": "local_file",
        "source_attribution_status": "DECLARED_NOT_VERIFIED",
        "source_sha256": fingerprint["sha256"],
        "size_bytes": fingerprint["size_bytes"],
        "integrity_status": "FINGERPRINT_RECORDED",
        "synthetic_status": "NOT_ESTABLISHED",
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }


def build_synthetic_provenance():
    """Generate provenance for internally created demo data."""

    result = build_synthetic_demo_payload()

    payload = result["payload"]
    manifest = result["manifest"]

    if not verify_payload_integrity(
        payload,
        manifest["payload_sha256"],
    ):
        raise ValueError("Synthetic payload integrity check failed.")

    source = get_source("synthetic_demo")

    return {
        "provenance_version": PROVENANCE_VERSION,
        "created_at_utc": _timestamp(),
        "source_id": source["source_id"],
        "source_name": source["name"],
        "evidence_type": source["evidence_type"],
        "dataset_id": manifest["dataset_id"],
        "data_origin": "internally_generated_demo",
        "source_attribution_status": "INTERNAL_GENERATOR",
        "payload_sha256": manifest["payload_sha256"],
        "record_count": manifest["record_count"],
        "dataset_context": manifest["dataset_context"],
        "integrity_status": "PAYLOAD_FINGERPRINT_MATCHED",
        "is_synthetic": True,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }