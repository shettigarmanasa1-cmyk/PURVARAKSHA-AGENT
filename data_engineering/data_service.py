"""Unified local data engineering service for PURVARAKSHA AGENT."""

from pathlib import Path
import json

from data_engineering.dataset_catalog import (
    list_sources,
    get_source,
    get_catalog_summary,
)

from data_engineering.quality_report import (
    build_quality_report,
    build_synthetic_quality_report,
)

from data_engineering.provenance import (
    build_file_provenance,
    build_synthetic_provenance,
    verify_file_integrity,
    verify_payload_integrity,
)

from data_engineering.payload_builder import (
    build_synthetic_demo_payload,
)

from data_engineering.data_pipeline import process_dataset


DATA_SERVICE_VERSION = "1.0.0"


class DataServiceError(ValueError):
    """Raised when a data service safeguard fails."""


class DataService:
    """Common interface for local data engineering operations."""

    def get_service_status(self):
        return {
            "service_version": DATA_SERVICE_VERSION,
            "service_status": "AVAILABLE",
            "supported_formats": ["csv", "xlsx"],
            "catalog": get_catalog_summary(),
            "synthetic_demo_supported": True,
            "real_data_review_supported": True,
            "automatic_real_data_ingestion": False,
            "clinical_use_approved": False,
            "individual_patient_prediction_eligible": False,
        }

    def list_data_sources(self):
        return list_sources()

    def get_data_source(self, source_id):
        return get_source(source_id)

    def assess_dataframe(
        self,
        data,
        *,
        source_id="user_upload",
    ):
        return build_quality_report(
            data,
            source_id=source_id,
        )

    def assess_local_file(
        self,
        file_path,
        *,
        source_id="user_upload",
    ):
        """Assess a trusted local CSV or XLSX path.

        This method is not a public file-upload endpoint.
        """

        path = Path(file_path)

        if path.suffix.lower() not in {".csv", ".xlsx"}:
            raise DataServiceError(
                "Unsupported dataset format."
            )

        provenance = build_file_provenance(
            path,
            source_id=source_id,
        )

        mapped, pipeline = process_dataset(
            path,
            apply_standardization=False,
            include_preview=False,
        )

        expected = provenance["source_sha256"]

        if pipeline.get("source_sha256") != expected:
            raise DataServiceError(
                "Pipeline source fingerprint mismatch."
            )

        quality = build_quality_report(
            mapped,
            source_id=source_id,
        )

        if not verify_file_integrity(path, expected):
            raise DataServiceError(
                "Dataset changed during assessment."
            )

        return {
            "service_version": DATA_SERVICE_VERSION,
            "service_status": "ASSESSMENT_COMPLETED",
            "quality_report": quality,
            "provenance": provenance,
            "source_integrity_verified": True,
            "raw_records_included": False,
            "repository_ingestion_performed": False,
            "repository_ingestion_approved": False,
            "analytics_approved": False,
            "production_approved": False,
            "individual_patient_prediction_eligible": False,
        }

    def get_synthetic_demo(self):
        """Return a validated fictional demonstration package."""

        result = build_synthetic_demo_payload()

        payload = result["payload"]
        manifest = result["manifest"]

        provenance = build_synthetic_provenance()
        quality = build_synthetic_quality_report()

        expected = manifest["payload_sha256"]

        if not verify_payload_integrity(payload, expected):
            raise DataServiceError(
                "Synthetic payload integrity failure."
            )

        if provenance["payload_sha256"] != expected:
            raise DataServiceError(
                "Synthetic provenance fingerprint mismatch."
            )

        if provenance["dataset_id"] != payload["dataset_id"]:
            raise DataServiceError(
                "Synthetic dataset identifier mismatch."
            )

        if not quality["synthetic_payload_candidate"]:
            raise DataServiceError(
                "Synthetic quality safeguards failed."
            )

        if not (
            len(payload["records"])
            == manifest["record_count"]
            == provenance["record_count"]
            == quality["record_summary"]["assessed_records"]
        ):
            raise DataServiceError(
                "Synthetic record count mismatch."
            )

        if not (
            manifest["dataset_context"]
            == provenance["dataset_context"]
            == quality["dataset_context"]
        ):
            raise DataServiceError(
                "Synthetic dataset context mismatch."
            )

        package = {
            "service_version": DATA_SERVICE_VERSION,
            "service_status": "SYNTHETIC_DEMO_READY",
            "is_synthetic": True,
            "payload": payload,
            "manifest": manifest,
            "provenance": provenance,
            "quality_report": quality,
            "payload_integrity_verified": True,
            "repository_ingestion_performed": False,
            "repository_ingestion_approved": False,
            "analytics_approved": False,
            "production_approved": False,
            "individual_patient_prediction_eligible": False,
        }

        json.dumps(package, allow_nan=False)

        return package