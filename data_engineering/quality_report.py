"""Controlled dataset quality summaries for agent integration."""

from copy import deepcopy

import pandas as pd

from data_engineering.data_pipeline import assess_dataframe

from data_engineering.agent_compatibility import (
    assess_agent_compatibility,
)

from data_engineering.dataset_catalog import get_source

from data_engineering.payload_builder import (
    generate_synthetic_demo,
)

from data_engineering.dataset_guard import (
    assess_dataset_guard,
)


QUALITY_REPORT_VERSION = "1.0.0"


def _approval_safeguards():
    return {
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "analytics_approved": False,
        "production_approved": False,
        "repository_ingestion_approved": False,
        "individual_patient_prediction_eligible": False,
    }


def _controlled_label(value, allowed):
    if isinstance(value, str) and value in allowed:
        return value

    return "UNKNOWN"


def build_quality_report(data, *, source_id="user_upload"):
    """Assess data without exposing raw records or approving ingestion."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if not data.columns.is_unique:
        raise ValueError("Duplicate columns are not permitted.")

    source = get_source(source_id)

    if source["is_synthetic"]:
        raise ValueError(
            "Use the internal synthetic quality report builder."
        )

    original = data.copy(deep=True)

    mapped, pipeline = assess_dataframe(
        data,
        apply_standardization=True,
        include_preview=False,
    )

    compatibility = assess_agent_compatibility(mapped)

    pd.testing.assert_frame_equal(original, data)

    if len(mapped) != len(original):
        raise ValueError(
            "Unexpected record count change during assessment."
        )

    pipeline_status = _controlled_label(
        pipeline.get("pipeline_status"),
        {
            "REVIEW_REQUIRED",
            "STRUCTURAL_CANDIDATE",
            "STRUCTURAL_SCREEN_PASSED",
            "VALIDATED",
            "FAILED",
            "EMPTY_DATASET",
        },
    )

    dataset_type = _controlled_label(
        pipeline.get("dataset_type"),
        {
            "aggregate",
            "aggregate_surveillance",
            "aggregated",
            "aggregated_surveillance",
            "isolate_level_candidate",
            "genome_linked",
            "genome_linked_ast",
            "mixed",
            "unknown",
        },
    )

    reporting_frequency = _controlled_label(
        pipeline.get("reporting_frequency"),
        {
            "daily",
            "weekly",
            "monthly",
            "quarterly",
            "semiannual",
            "annual",
            "mixed",
            "unknown",
        },
    )

    return {
        "quality_report_version": QUALITY_REPORT_VERSION,
        "source_id": source["source_id"],
        "source_name": source["name"],
        "source_attribution_status": "DECLARED_NOT_VERIFIED",
        "data_origin": "user_supplied_dataframe",
        "quality_status": "REVIEW_REQUIRED",
        "pipeline_status": pipeline_status,
        "dataset_type": dataset_type,
        "reporting_frequency": reporting_frequency,
        "record_summary": {
            "input_records": int(len(original)),
            "assessed_records": int(len(mapped)),
            "input_columns": int(len(original.columns)),
            "assessed_columns": int(len(mapped.columns)),
            "records_removed": int(
                pipeline.get("records_removed", 0)
            ),
            "records_added": int(
                pipeline.get("records_added", 0)
            ),
        },
        "agent_compatibility": {
            "status": compatibility["compatibility_status"],
            "compatible_records": int(
                compatibility["compatible_records"]
            ),
            "incompatible_records": int(
                compatibility["incompatible_records"]
            ),
            "duplicate_records": int(
                compatibility["duplicate_records"]
            ),
        },
        "original_data_preserved": True,
        "raw_records_included": False,
        "file_paths_included": False,
        "limitations": [
            "Structural assessment only.",
            "Source attribution has not been independently verified.",
            "Record compatibility does not establish dataset eligibility.",
            "Scientific review and authorization are required.",
            "Not intended for individual patient prediction.",
        ],
        **_approval_safeguards(),
    }


def build_synthetic_quality_report():
    """Assess internally generated fictional demonstration records."""

    data, metadata = generate_synthetic_demo()

    original = data.copy(deep=True)

    guard = assess_dataset_guard(
        data,
        metadata=metadata,
    )

    compatibility = guard["record_compatibility"]

    pd.testing.assert_frame_equal(original, data)

    eligible = guard["synthetic_payload_candidate"]

    return {
        "quality_report_version": QUALITY_REPORT_VERSION,
        "source_id": "synthetic_demo",
        "source_name": "Member 1 Synthetic AMR Demonstration",
        "source_attribution_status": "INTERNAL_GENERATOR",
        "data_origin": "internally_generated_demo",
        "is_synthetic": True,
        "quality_status": (
            "SYNTHETIC_DEMO_STRUCTURALLY_VALIDATED"
            if eligible
            else "REVIEW_REQUIRED"
        ),
        "record_summary": {
            "input_records": int(len(data)),
            "assessed_records": int(len(data)),
            "records_removed": 0,
            "records_added": 0,
        },
        "agent_compatibility": {
            "status": compatibility["compatibility_status"],
            "compatible_records": int(
                compatibility["compatible_records"]
            ),
            "incompatible_records": int(
                compatibility["incompatible_records"]
            ),
            "duplicate_records": int(
                compatibility["duplicate_records"]
            ),
        },
        "dataset_context": deepcopy(
            guard["dataset_context"]
        ),
        "blocking_reasons": list(
            guard["blocking_reasons"]
        ),
        "synthetic_payload_candidate": eligible,
        "original_data_preserved": True,
        "raw_records_included": False,
        "file_paths_included": False,
        "limitations": [
            "Internally generated fictional demonstration data.",
            "Not evidence of real antimicrobial resistance.",
            "Structural validation does not establish clinical validity.",
            "Not intended for individual patient prediction.",
        ],
        **_approval_safeguards(),
    }