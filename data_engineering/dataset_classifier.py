"""Conservative classification of AMR dataset structures."""

from collections import Counter

import pandas as pd

from data_engineering.column_mapper import map_columns
from data_engineering.text_utils import is_missing_text


ISOLATE_FIELDS = {
    "ast_result",
    "mic_value",
    "zone_diameter",
    "zone_diameter_mm",
}

COUNT_FIELDS = {
    "number_tested",
    "number_resistant",
    "number_susceptible",
    "number_intermediate",
}

RESISTANCE_PERCENTAGE_FIELDS = {
    "resistance_percentage",
    "reported_resistance_percentage",
}

SUSCEPTIBILITY_PERCENTAGE_FIELDS = {
    "susceptibility_percentage",
    "reported_susceptibility_percentage",
}

OTHER_AGGREGATE_FIELDS = {
    "intermediate_percentage",
    "reported_intermediate_percentage",
}

GENOME_FIELDS = {
    "genome_id",
    "genome_join_id",
    "genome_identifier",
    "genome_name",
}

BACKEND_CATEGORY = {
    "isolate_level_candidate": "isolate_level",
    "genome_linked_amr": "unknown",
    "aggregated_count_based": "aggregated",
    "aggregated_percentage_based": "aggregated",
    "aggregated_susceptibility_based": "aggregated",
    "aggregated_susceptibility_intermediate": "unknown",
    "aggregated_antibiotic_group": "unknown",
    "aggregated_reported_target": "unknown",
    "mixed": "unknown",
    "unknown": "unknown",
}


def populated(value):
    """Check whether a scalar contains a reported value."""

    return not is_missing_text(value)


def has_value(row, fields):
    """Check whether any recognized field is populated."""

    return any(
        field in row and populated(row[field])
        for field in fields
    )


def normalized_value(row, field):
    """Normalize categorical metadata for comparison only."""

    value = row.get(field)

    if not populated(value):
        return ""

    return str(value).strip().casefold()


def has_typed_measurement(row):
    """Recognize explicitly typed quantitative observations."""

    if not has_value(row, {"measurement_value"}):
        return False

    measurement_type = normalized_value(
        row, "measurement_type"
    )

    measurement_unit = normalized_value(
        row, "measurement_unit"
    )

    try:
        import math

        value = float(row["measurement_value"])

        if not math.isfinite(value) or value < 0:
            return False

    except (TypeError, ValueError):
        return False

    if measurement_type == "mic":
        return measurement_unit == "mg/l" and value > 0

    if measurement_type == "zone_diameter":
        return measurement_unit == "mm"

    return False


def classify_record(row):
    """Identify the probable structure of one observation."""

    has_isolate = (
        has_value(row, ISOLATE_FIELDS)
        or has_typed_measurement(row)
    )

    has_genome = has_value(row, GENOME_FIELDS)

    has_counts = has_value(row, COUNT_FIELDS)

    has_resistance_percentage = has_value(
        row,
        RESISTANCE_PERCENTAGE_FIELDS
    )

    has_susceptibility_percentage = has_value(
        row,
        SUSCEPTIBILITY_PERCENTAGE_FIELDS
    )

    has_other_aggregate = has_value(
        row,
        OTHER_AGGREGATE_FIELDS
    )

    has_aggregate = any([
        has_counts,
        has_resistance_percentage,
        has_susceptibility_percentage,
        has_other_aggregate,
    ])

    if has_isolate and has_aggregate:
        return "mixed"

    if has_genome and has_aggregate:
        return "mixed"

    if not has_value(row, {"organism"}):
        return "unknown"

    if not has_value(row, {"antibiotic"}):
        return "unknown"

    declared_type = normalized_value(
        row, "dataset_type"
    )

    antibiotic_level = normalized_value(
        row, "antibiotic_level"
    )

    reported_ast_category = normalized_value(
        row, "reported_ast_category"
    )

    declared_genome = declared_type in {
        "genome_linked_amr",
        "genome_linked_amr_phenotype",
    }

    declared_aggregate = declared_type in {
        "aggregated",
        "aggregated_surveillance",
    }

    if declared_aggregate and has_isolate:
        return "mixed"

    if declared_genome and has_aggregate:
        return "mixed"

    if has_genome and has_isolate:
        return "genome_linked_amr"

    if declared_genome:
        return "unknown"

    if has_isolate:
        return "isolate_level_candidate"

    if has_aggregate:

        if antibiotic_level == "antibiotic_group":
            return "aggregated_antibiotic_group"

        if antibiotic_level == "reported_target":
            return "aggregated_reported_target"

        if reported_ast_category in {"s", "i"}:

            if has_value(row, {"number_resistant"}):
                return "mixed"

            if has_resistance_percentage:
                return "mixed"

            return "aggregated_susceptibility_intermediate"

    if has_value(row, {"number_tested"}) and has_value(
        row,
        {
            "number_resistant",
            "number_susceptible",
            "number_intermediate",
        }
    ):
        return "aggregated_count_based"

    if has_resistance_percentage:
        return "aggregated_percentage_based"

    if has_susceptibility_percentage:
        return "aggregated_susceptibility_based"

    return "unknown"


def classify_dataset(data):
    """Classify a dataset without granting analytical approval."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    mapped, mapping_report = map_columns(data)

    counts = Counter()

    for row in mapped.to_dict(orient="records"):

        category = classify_record(row)

        counts[category] += 1

    known_categories = {
        category
        for category in counts
        if category != "unknown"
    }

    reasons = []

    if mapped.empty:

        dataset_type = "unknown"

        reasons.append("EMPTY_DATASET")

    elif "mixed" in known_categories:

        dataset_type = "mixed"

        reasons.append(
            "INCOMPATIBLE_OBSERVATION_TYPES"
        )

    elif len(known_categories) > 1:

        dataset_type = "mixed"

        reasons.append(
            "MULTIPLE_OBSERVATION_TYPES"
        )

    elif not known_categories:

        dataset_type = "unknown"

        reasons.append(
            "INSUFFICIENT_CLASSIFICATION_EVIDENCE"
        )

    elif counts.get("unknown", 0) > 0:

        dataset_type = "unknown"

        reasons.append(
            "PARTIALLY_UNCLASSIFIED_DATASET"
        )

    else:

        dataset_type = next(iter(known_categories))

    if mapping_report["mapping_status"] == "REVIEW_REQUIRED":

        reasons.append(
            "COLUMN_MAPPING_REQUIRES_REVIEW"
        )

    if dataset_type == "genome_linked_amr":

        reasons.append(
            "GENOME_LINKED_RECORDS_REQUIRE_SEPARATE_REVIEW"
        )

    if dataset_type == "isolate_level_candidate":

        reasons.append(
            "CLINICAL_ISOLATE_STATUS_NOT_VERIFIED"
        )

    if dataset_type == "aggregated_percentage_based":

        reasons.append(
            "EXACT_RESISTANT_COUNTS_NOT_ESTABLISHED"
        )

    if dataset_type == "aggregated_susceptibility_based":

        reasons.append(
            "SUSCEPTIBILITY_IS_NOT_RESISTANCE"
        )

    if dataset_type == "aggregated_antibiotic_group":

        reasons.append(
            "ANTIBIOTIC_GROUP_NOT_INDIVIDUAL_DRUG"
        )

    if dataset_type == "aggregated_reported_target":

        reasons.append(
            "REPORTED_TARGET_REQUIRES_SEMANTIC_REVIEW"
        )

    if dataset_type == "aggregated_susceptibility_intermediate":

        reasons.append(
            "SUSCEPTIBILITY_INTERMEDIATE_NOT_RESISTANCE"
        )

    if mapping_report["ambiguous_columns"]:

        reasons.append(
            "AMBIGUOUS_COLUMNS_REQUIRE_REVIEW"
        )

    backend_category = BACKEND_CATEGORY[dataset_type]

    if mapping_report["mapping_status"] == "REVIEW_REQUIRED":

        backend_category = "unknown"

    return {
        "dataset_type": dataset_type,
        "proposed_backend_category": backend_category,
        "record_count": len(mapped),
        "column_count": len(mapped.columns),
        "record_type_counts": dict(sorted(counts.items())),
        "unclassified_records": counts.get("unknown", 0),
        "classification_status": (
            "REVIEW_REQUIRED"
            if reasons
            else "STRUCTURE_IDENTIFIED"
        ),
        "classification_reasons": reasons,
        "classification_basis": (
            "COLUMN_NAMES_AND_POPULATED_VALUES"
        ),
        "mapping_status": mapping_report["mapping_status"],
        "ambiguous_columns": mapping_report["ambiguous_columns"],
        "unmapped_column_count": len(
            mapping_report["unmapped_columns"]
        ),
        "clinical_isolate_verified": False,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_EVALUATED",
        "backend_compatibility_verified": False,
        "analytics_approved": False,
        "production_approved": False,
        "individual_patient_prediction_eligible": False,
        "records_removed": 0,
        "values_modified": 0,
    }
