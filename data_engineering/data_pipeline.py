"""Unified AMR data engineering and structural assessment pipeline."""

from pathlib import Path

import pandas as pd

from data_engineering.ingestion import ingest_dataset
from data_engineering.column_mapper import map_columns
from data_engineering.validation import validate_dataset
from data_engineering.dataset_classifier import classify_dataset
from data_engineering.time_assessment import assess_time
from data_engineering.suitability_engine import assess_suitability
from data_engineering.value_standardizer import standardize_values
from data_engineering.dataset_preview import generate_preview


PIPELINE_VERSION = "1.1.0"

PIPELINE_STAGES = (
    "column_mapping",
    "quality_validation",
    "dataset_classification",
    "temporal_assessment",
    "analytical_suitability",
)


def assess_dataframe(
    data,
    *,
    metadata=None,
    required_columns=None,
    apply_standardization=False,
    include_preview=True,
):
    """Assess a DataFrame without modifying its original records."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if metadata is not None and not isinstance(metadata, dict):
        raise TypeError("Metadata must be a dictionary.")

    if not isinstance(apply_standardization, bool):
        raise TypeError("Standardization option must be boolean.")

    if not isinstance(include_preview, bool):
        raise TypeError("Preview option must be boolean.")

    original = data.copy(deep=True)

    mapped, mapping = map_columns(data)

    mapped_before_standardization = mapped.copy(deep=True)

    standardization = None

    if apply_standardization:
        mapped, standardization = standardize_values(mapped)

    quality = validate_dataset(
        mapped,
        metadata=metadata,
        required_columns=required_columns,
    )

    classification = classify_dataset(mapped)

    temporal = assess_time(mapped)

    suitability = assess_suitability(mapped)

    if (
        quality["validation_status"] != "STRUCTURAL_SCREEN_PASSED"
        or mapping["mapping_status"] == "REVIEW_REQUIRED"
        or (
            standardization is not None
            and standardization["standardization_status"]
            == "REVIEW_REQUIRED"
        )
    ):
        for assessment in suitability["assessments"]:
            if assessment["structural_candidate"]:
                assessment["structural_candidate"] = False
                assessment["status"] = "REVIEW_REQUIRED"
                assessment["reasons"].append(
                    "PIPELINE_REVIEW_REQUIRED"
                )

        suitability["structural_candidates"] = []

        suitability["review_required_analyses"] = [
            item["analysis_type"]
            for item in suitability["assessments"]
            if item["status"] == "REVIEW_REQUIRED"
        ]

    preview = (
        generate_preview(mapped)
        if include_preview
        else None
    )

    stages = list(PIPELINE_STAGES)

    if apply_standardization:
        stages.insert(1, "value_standardization")

    if include_preview:
        stages.append("dataset_preview")

    pd.testing.assert_frame_equal(original, data)

    if len(mapped) != len(original):
        raise RuntimeError(
            "Column mapping changed the record count."
        )

    if mapped.shape[1] != original.shape[1]:
        raise RuntimeError(
            "Column mapping changed the column count."
        )

    pd.testing.assert_frame_equal(
        original.reset_index(drop=True).set_axis(
            range(original.shape[1]), axis=1
        ),
        mapped_before_standardization.reset_index(
            drop=True
        ).set_axis(
            range(mapped_before_standardization.shape[1]),
            axis=1,
        ),
    )

    if quality["error_count"] > 0:

        pipeline_status = "STRUCTURAL_VALIDATION_FAILED"

    elif (
        quality["validation_status"] !=
        "STRUCTURAL_SCREEN_PASSED"
        or mapping["mapping_status"] == "REVIEW_REQUIRED"
        or classification["classification_status"] ==
        "REVIEW_REQUIRED"
        or suitability["review_required_analyses"]
        or (
            standardization is not None
            and standardization["standardization_status"]
            == "REVIEW_REQUIRED"
        )
    ):

        pipeline_status = "REVIEW_REQUIRED"

    else:

        pipeline_status = "STRUCTURAL_SCREEN_COMPLETED"

    result = {
        "pipeline_version": PIPELINE_VERSION,
        "pipeline_status": pipeline_status,
        "completed_stages": stages,

        "record_count": len(original),
        "column_count": len(original.columns),

        "dataset_type": classification["dataset_type"],
        "reporting_frequency": temporal["reporting_frequency"],

        "mapping": mapping,
        "quality": quality,
        "classification": classification,
        "temporal_assessment": temporal,
        "suitability": suitability,

        "source_metadata_provided": metadata is not None,
        "source_sha256": (
            metadata.get("source_sha256")
            if metadata is not None
            else None
        ),

        "value_standardization_applied": apply_standardization,
        "dataset_preview_generated": include_preview,

        "standardization": standardization,
        "preview": preview,

        "original_dataframe_preserved": True,
        "records_removed": 0,
        "records_added": 0,
        "values_modified": (
            standardization["values_modified"]
            if standardization is not None
            else 0
        ),

        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "data_origin": "unknown",

        "clinical_isolate_verified": False,
        "backend_compatibility_verified": False,
        "analytics_approved": False,
        "production_approved": False,
        "individual_patient_prediction_eligible": False,

        "available_analyses": [],
        "approved_analyses": [],
        "models_executed": 0,
    }

    return mapped, result


def process_dataset(
    file_path,
    *,
    worksheet=None,
    delimiter=None,
    required_columns=None,
    apply_standardization=False,
    include_preview=True,
):
    """Ingest and assess a supported CSV or Excel dataset."""

    path = Path(file_path)

    data, metadata = ingest_dataset(
        path,
        worksheet=worksheet,
        delimiter=delimiter,
    )

    mapped, result = assess_dataframe(
        data,
        metadata=metadata,
        required_columns=required_columns,
        apply_standardization=apply_standardization,
        include_preview=include_preview,
    )

    result["completed_stages"] = [
        "file_ingestion",
        *result["completed_stages"],
    ]

    result["ingestion"] = metadata

    result["source_file"] = metadata.get("source_file")

    result["source_sha256"] = metadata.get("source_sha256")

    result["original_file_unchanged"] = metadata.get(
        "original_file_unchanged",
        False,
    )

    return mapped, result
