"""Preliminary analytical suitability screening for AMR datasets."""

import pandas as pd

from data_engineering.column_mapper import map_columns
from data_engineering.dataset_classifier import classify_dataset
from data_engineering.time_assessment import assess_time
from data_engineering.validation import validate_dataset
from data_engineering.text_utils import is_missing_text


BACKEND_ANALYSES = (
    "resistance",
    "antibiogram",
    "mic",
    "aggregated_resistance",
    "monthly_trends",
    "forecasting",
    "anomaly_detection",
    "early_warning",
    "alert_explanation",
)

ADDITIONAL_ANALYSES = (
    "reported_resistance_summary",
    "susceptibility_summary",
    "genome_linked_ast_summary",
    "genome_linked_mic_summary",
    "zone_analysis",
    "annual_trends",
    "semiannual_summary",
    "individual_patient_prediction",
)

ANALYSIS_TYPES = (
    BACKEND_ANALYSES + ADDITIONAL_ANALYSES
)

MONTHLY_ANALYSES = (
    "monthly_trends",
    "forecasting",
    "anomaly_detection",
    "early_warning",
    "alert_explanation",
)

AGGREGATE_TYPES = {
    "aggregated_count_based",
    "aggregated_percentage_based",
    "aggregated_susceptibility_based",
    "aggregated_susceptibility_intermediate",
    "aggregated_antibiotic_group",
    "aggregated_reported_target",
}


def populated_column(data, column):

    if column not in data.columns:
        return False

    return any(
        not is_missing_text(value)
        for value in data[column]
    )


def has_columns(data, columns):

    """Check whether required values coexist in at least one record."""

    columns = tuple(columns)

    if data.empty or not columns:
        return False

    if any(column not in data.columns for column in columns):
        return False

    return any(
        all(
            not is_missing_text(value)
            for value in row
        )
        for row in data.loc[:, list(columns)].itertuples(
            index=False,
            name=None
        )
    )


def make_assessment(
    analysis_type,
    status,
    reasons=None,
):

    return {
        "analysis_type": analysis_type,
        "status": status,
        "reasons": list(reasons or []),
        "backend_service_listed": (
            analysis_type in BACKEND_ANALYSES
        ),
        "structural_candidate": (
            status == "STRUCTURAL_CANDIDATE"
        ),
        "available": False,
        "execution_approved": False,
        "scientific_validation_status": (
            "NOT_ESTABLISHED"
        ),
        "authorization_status": "NOT_EVALUATED",
    }


def measurement_present(data, measurement_type):

    if not has_columns(
        data,
        (
            "measurement_type",
            "measurement_value",
            "measurement_unit",
        )
    ):
        return False

    types = (
        data["measurement_type"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    selected = data.loc[
        types.eq(measurement_type.casefold())
    ]

    return has_columns(
        selected,
        (
            "measurement_value",
            "measurement_unit",
        )
    )


def assess_analysis(
    data,
    classification,
    temporal,
    quality,
    analysis_type,
):

    dataset_type = classification["dataset_type"]

    frequency = temporal["reporting_frequency"]

    def result(status, *reasons):

        return make_assessment(
            analysis_type,
            status,
            reasons,
        )

    if analysis_type == "individual_patient_prediction":

        return result(
            "UNSUPPORTED",
            "CURRENT_DATASETS_NOT_VALIDATED_FOR_PATIENT_PREDICTION",
        )

    if data.empty:

        return result(
            "INSUFFICIENT_DATA",
            "EMPTY_DATASET",
        )

    if quality["error_count"] > 0:

        return result(
            "REVIEW_REQUIRED",
            "DATA_QUALITY_ERRORS_MUST_BE_RESOLVED",
        )

    if dataset_type in {"unknown", "mixed"}:

        return result(
            "REVIEW_REQUIRED",
            "DATASET_STRUCTURE_UNKNOWN_OR_MIXED",
        )

    if analysis_type in MONTHLY_ANALYSES:

        if frequency != "monthly":

            return result(
                "UNSUPPORTED",
                "GENUINE_MONTHLY_FREQUENCY_REQUIRED",
            )

        if dataset_type not in {
            "aggregated_count_based",
            "aggregated_percentage_based",
        }:

            return result(
                "UNSUPPORTED",
                "COMPATIBLE_AGGREGATED_DATA_REQUIRED",
            )

        if temporal["records_with_temporal_issues"]:

            return result(
                "REVIEW_REQUIRED",
                "TEMPORAL_RECORD_ISSUES",
            )

        if temporal[
            "records_with_missing_or_unresolved_year"
        ]:

            return result(
                "REVIEW_REQUIRED",
                "MISSING_TEMPORAL_INFORMATION",
            )

        groups = temporal[
            "monthly_group_assessments"
        ]

        if not groups:

            return result(
                "INSUFFICIENT_DATA",
                "NO_MONTHLY_SERIES_IDENTIFIED",
            )

        if analysis_type == "monthly_trends":

            if not has_columns(
                data,
                ("number_tested", "number_resistant")
            ):

                return result(
                    "INSUFFICIENT_DATA",
                    "EXACT_RESISTANCE_COUNTS_REQUIRED",
                )

            if any(
                group["temporal_issues"]
                for group in groups
            ):

                return result(
                    "REVIEW_REQUIRED",
                    "MONTHLY_SERIES_HAS_TEMPORAL_ISSUES",
                )

        else:

            if not populated_column(
                data,
                "resistance_percentage"
            ):

                return result(
                    "INSUFFICIENT_DATA",
                    "BACKEND_RESISTANCE_PERCENTAGE_REQUIRED",
                )

            screen = (
                "forecast_time_screen_passed"
                if analysis_type == "forecasting"
                else "anomaly_time_screen_passed"
            )

            if not any(
                group[screen]
                for group in groups
            ):

                return result(
                    "INSUFFICIENT_DATA",
                    "MONTHLY_OBSERVATION_REQUIREMENTS_NOT_MET",
                )

        return result(
            "REVIEW_REQUIRED",
            "MONTHLY_STRUCTURE_IDENTIFIED",
            "SOURCE_CONTEXT_AND_BACKEND_VALIDATION_REQUIRED",
        )

    if analysis_type in {
        "resistance",
        "antibiogram",
        "mic",
    }:

        if dataset_type != "isolate_level_candidate":

            return result(
                "UNSUPPORTED",
                "SUITABLE_ISOLATE_LEVEL_DATA_REQUIRED",
            )

        required = (
            ("mic_value", "mic_unit")
            if analysis_type == "mic"
            else ("ast_result",)
        )

        if not has_columns(data, required):

            return result(
                "INSUFFICIENT_DATA",
                "REQUIRED_MEASUREMENTS_MISSING",
            )

        return result(
            "REVIEW_REQUIRED",
            "CLINICAL_ISOLATE_IDENTITY_NOT_VERIFIED",
            "TESTING_METHOD_AND_BREAKPOINT_REVIEW_REQUIRED",
        )

    if analysis_type == "aggregated_resistance":

        if dataset_type != "aggregated_count_based":

            return result(
                "UNSUPPORTED",
                "INDIVIDUAL_ANTIBIOTIC_RESISTANCE_COUNTS_REQUIRED",
            )

        if not has_columns(
            data,
            ("number_tested", "number_resistant")
        ):

            return result(
                "INSUFFICIENT_DATA",
                "EXACT_RESISTANCE_COUNTS_MISSING",
            )

        if quality["validation_status"] != (
            "STRUCTURAL_SCREEN_PASSED"
        ):

            return result(
                "REVIEW_REQUIRED",
                "DATA_QUALITY_REVIEW_REQUIRED",
            )

        if classification["mapping_status"] != (
            "STRUCTURAL_MAPPING_COMPLETED"
        ):

            return result(
                "REVIEW_REQUIRED",
                "COLUMN_MAPPING_REVIEW_REQUIRED",
            )

        return result(
            "STRUCTURAL_CANDIDATE",
            "COUNT_BASED_STRUCTURE_IDENTIFIED",
            "BACKEND_VALIDATION_STILL_REQUIRED",
        )

    if analysis_type == "reported_resistance_summary":

        if dataset_type not in {
            "aggregated_count_based",
            "aggregated_percentage_based",
        }:

            return result(
                "UNSUPPORTED",
                "INDIVIDUAL_ANTIBIOTIC_RESISTANCE_DATA_REQUIRED",
            )

        if not any(
            populated_column(data, field)
            for field in (
                "resistance_percentage",
                "reported_resistance_percentage",
            )
        ):

            return result(
                "INSUFFICIENT_DATA",
                "REPORTED_PERCENTAGE_MISSING",
            )

        return result(
            "REVIEW_REQUIRED",
            "DESCRIPTIVE_RESEARCH_SUMMARY_ONLY",
            "DO_NOT_RECONSTRUCT_EXACT_COUNTS_FROM_PERCENTAGES",
        )

    if analysis_type == "susceptibility_summary":

        if dataset_type not in {
            "aggregated_susceptibility_based",
            "aggregated_susceptibility_intermediate",
            "aggregated_count_based",
        }:

            return result(
                "UNSUPPORTED",
                "AGGREGATED_SUSCEPTIBILITY_DATA_REQUIRED",
            )

        if not any(
            populated_column(data, field)
            for field in (
                "number_susceptible",
                "susceptibility_percentage",
                "reported_susceptibility_percentage",
            )
        ):

            return result(
                "INSUFFICIENT_DATA",
                "SUSCEPTIBILITY_VALUES_NOT_ESTABLISHED",
            )

        return result(
            "REVIEW_REQUIRED",
            "PRESERVE_SUSCEPTIBLE_AND_INTERMEDIATE_CATEGORIES",
            "DO_NOT_INFER_RESISTANCE_AS_COMPLEMENT",
        )

    if analysis_type == "genome_linked_ast_summary":

        if dataset_type != "genome_linked_amr":

            return result(
                "UNSUPPORTED",
                "GENOME_LINKED_DATA_REQUIRED",
            )

        if not populated_column(data, "ast_result"):

            return result(
                "INSUFFICIENT_DATA",
                "AST_RESULTS_MISSING",
            )

        return result(
            "REVIEW_REQUIRED",
            "GENOME_LINKED_RESEARCH_ONLY",
            "LABORATORY_EVIDENCE_AND_DEDUPLICATION_REVIEW_REQUIRED",
        )

    if analysis_type == "genome_linked_mic_summary":

        if dataset_type != "genome_linked_amr":

            return result(
                "UNSUPPORTED",
                "GENOME_LINKED_DATA_REQUIRED",
            )

        if not (
            measurement_present(data, "MIC")
            or has_columns(
                data,
                ("mic_value", "mic_unit")
            )
        ):

            return result(
                "INSUFFICIENT_DATA",
                "MIC_MEASUREMENTS_MISSING",
            )

        return result(
            "REVIEW_REQUIRED",
            "EXACT_AND_CENSORED_MIC_MUST_REMAIN_SEPARATE",
            "MIC_UNIT_AND_METHOD_VALIDATION_REQUIRED",
        )

    if analysis_type == "zone_analysis":

        if dataset_type not in {
            "genome_linked_amr",
            "isolate_level_candidate",
        }:

            return result(
                "UNSUPPORTED",
                "QUANTITATIVE_ZONE_DATA_REQUIRED",
            )

        if not (
            measurement_present(data, "ZONE_DIAMETER")
            or populated_column(data, "zone_diameter")
            or populated_column(data, "zone_diameter_mm")
        ):

            return result(
                "INSUFFICIENT_DATA",
                "ZONE_MEASUREMENTS_MISSING",
            )

        return result(
            "REVIEW_REQUIRED",
            "ZONE_MEASUREMENTS_ARE_NOT_MIC_VALUES",
            "METHOD_AND_UNIT_VALIDATION_REQUIRED",
        )

    if analysis_type == "annual_trends":

        if frequency != "annual":

            return result(
                "UNSUPPORTED",
                "CONSISTENT_ANNUAL_FREQUENCY_REQUIRED",
            )

        if dataset_type not in AGGREGATE_TYPES:

            return result(
                "UNSUPPORTED",
                "AGGREGATED_ANNUAL_DATA_REQUIRED",
            )

        if temporal["distinct_year_count"] < 2:

            return result(
                "INSUFFICIENT_DATA",
                "MULTIPLE_REPORTING_YEARS_REQUIRED",
            )

        return result(
            "REVIEW_REQUIRED",
            "ANNUAL_COVERAGE_IDENTIFIED",
            "COMPARABLE_ORGANISM_DRUG_SOURCE_SERIES_REQUIRED",
            "CURRENT_BACKEND_ANNUAL_SERVICE_NOT_ESTABLISHED",
        )

    if analysis_type == "semiannual_summary":

        if dataset_type not in AGGREGATE_TYPES:

            return result(
                "UNSUPPORTED",
                "AGGREGATED_DATA_REQUIRED",
            )

        if not temporal["frequency_counts"].get(
            "semiannual", 0
        ):

            return result(
                "UNSUPPORTED",
                "NO_SEMIANNUAL_OBSERVATIONS",
            )

        return result(
            "REVIEW_REQUIRED",
            "SEMIANNUAL_RECORDS_MUST_BE_SEPARATED",
            "DO_NOT_POOL_ANNUAL_AND_SEMIANNUAL_RECORDS",
        )

    return result(
        "UNSUPPORTED",
        "ANALYSIS_NOT_IMPLEMENTED",
    )


def assess_suitability(data):

    if not isinstance(data, pd.DataFrame):

        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    mapped, mapping = map_columns(data)

    classification = classify_dataset(data)

    temporal = assess_time(data)

    quality = validate_dataset(mapped)

    assessments = [
        assess_analysis(
            mapped,
            classification,
            temporal,
            quality,
            analysis_type,
        )
        for analysis_type in ANALYSIS_TYPES
    ]

    structural_candidates = [
        item["analysis_type"]
        for item in assessments
        if item["status"] == "STRUCTURAL_CANDIDATE"
    ]

    review_required = [
        item["analysis_type"]
        for item in assessments
        if item["status"] == "REVIEW_REQUIRED"
    ]

    unsupported = [
        item["analysis_type"]
        for item in assessments
        if item["status"] == "UNSUPPORTED"
    ]

    insufficient = [
        item["analysis_type"]
        for item in assessments
        if item["status"] == "INSUFFICIENT_DATA"
    ]

    return {
        "record_count": len(data),
        "dataset_type": classification["dataset_type"],
        "proposed_backend_category": (
            classification["proposed_backend_category"]
        ),
        "reporting_frequency": (
            temporal["reporting_frequency"]
        ),
        "mapping_status": mapping["mapping_status"],
        "validation_status": quality["validation_status"],
        "total_analyses": len(assessments),
        "assessments": assessments,
        "structural_candidates": structural_candidates,
        "review_required_analyses": review_required,
        "unsupported_analyses": unsupported,
        "insufficient_data_analyses": insufficient,
        "available_analyses": [],
        "approved_analyses": [],
        "classification": classification,
        "temporal_assessment": temporal,
        "quality_summary": {
            "validation_status": quality["validation_status"],
            "issue_count": quality["issue_count"],
            "error_count": quality["error_count"],
        },
        "analytics_approved": False,
        "production_approved": False,
        "clinical_isolate_verified": False,
        "individual_patient_prediction_eligible": False,
        "backend_compatibility_verified": False,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "models_executed": 0,
        "records_removed": 0,
        "values_modified": 0,
    }
