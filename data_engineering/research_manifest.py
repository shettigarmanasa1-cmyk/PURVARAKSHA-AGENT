"""Verified research dataset inventory and integration restrictions."""

from copy import deepcopy

MANIFEST_VERSION = "1.0.0"

_DATASETS = [
    (
        "bvbrc_sir",
        "bvbrc_standardized_sir_research.csv",
        "bvbrc",
        5301,
        "genome_linked_amr",
        "irregular",
        "Genome-linked AST pattern research",
    ),
    (
        "bvbrc_mic",
        "bvbrc_standardized_exact_mic_research.csv",
        "bvbrc",
        126,
        "genome_linked_amr",
        "irregular",
        "MIC distribution research",
    ),
    (
        "bvbrc_zone",
        "bvbrc_standardized_zone_research.csv",
        "bvbrc",
        1369,
        "genome_linked_amr",
        "irregular",
        "Zone measurement research",
    ),
    (
        "who_glass_aggregate",
        "who_glass_aggregate_research.csv",
        "who_glass",
        265,
        "aggregated_count_based",
        "annual",
        "Aggregate resistance surveillance",
    ),
    (
        "who_glass_groups",
        "who_glass_group_indicators.csv",
        "who_glass",
        70,
        "aggregated_antibiotic_group",
        "annual",
        "Antibiotic group indicator research",
    ),
    (
        "who_glass_time_series",
        "who_glass_time_series.csv",
        "who_glass",
        6,
        "aggregated_reported_target",
        "annual",
        "Historical reported indicator analysis",
    ),
    (
        "icmr_candidates",
        "icmr_multi_year_structural_candidates.csv",
        "icmr_amrsn",
        798,
        "aggregated_susceptibility_intermediate",
        "annual",
        "Susceptibility and intermediate surveillance",
    ),
    (
        "ncdc_candidates",
        "ncdc_standardized_research_candidates.csv",
        "ncdc_nars_net",
        571,
        "aggregated_percentage_based",
        "mixed",
        "Reported resistance percentage surveillance",
    ),
]


def list_research_datasets():
    """Return previously verified inventory metadata."""

    entries = []

    for (
        dataset_id,
        filename,
        source_id,
        records,
        evidence_type,
        frequency,
        potential_use,
    ) in _DATASETS:

        entries.append({
            "dataset_id": dataset_id,
            "filename": filename,
            "source_id": source_id,
            "verified_record_count": records,
            "evidence_type": evidence_type,
            "reporting_frequency": frequency,
            "potential_research_use": potential_use,
            "previous_integrity_status": "VERIFIED",
            "current_integrity_rechecked": False,
            "availability_status": "ORIGINAL_PROJECT_VERIFIED",
            "agent_compatibility": "INCOMPATIBLE",
            "compatible_records": 0,
            "incompatible_records": records,
            "integration_status": "REVIEW_REQUIRED",
            "authorization_status": "NOT_ESTABLISHED",
            "scientific_validation_status": "NOT_ESTABLISHED",
            "is_synthetic": False,
            "transfer_approved": False,
            "transfer_performed": False,
            "redistribution_approved": False,
            "repository_ingestion_approved": False,
            "analytics_approved": False,
            "production_approved": False,
            "clinical_use_approved": False,
            "monthly_forecasting_eligible": False,
            "individual_patient_prediction_eligible": False,
        })

    return deepcopy(entries)


def get_research_dataset(dataset_id):

    if not isinstance(dataset_id, str):
        raise TypeError("Dataset identifier must be text.")

    for entry in list_research_datasets():

        if entry["dataset_id"] == dataset_id:
            return entry

    raise KeyError("Unknown research dataset.")


def list_research_datasets_by_source(source_id):

    allowed = {
        "bvbrc",
        "who_glass",
        "icmr_amrsn",
        "ncdc_nars_net",
    }

    if not isinstance(source_id, str):
        raise TypeError("Source identifier must be text.")

    if source_id not in allowed:
        raise KeyError("Unknown research source.")

    return [
        entry
        for entry in list_research_datasets()
        if entry["source_id"] == source_id
    ]


def get_research_manifest_summary():

    entries = list_research_datasets()

    source_counts = {}

    for entry in entries:

        source = entry["source_id"]

        source_counts[source] = (
            source_counts.get(source, 0)
            + entry["verified_record_count"]
        )

    return {
        "manifest_version": MANIFEST_VERSION,
        "total_datasets": len(entries),
        "total_sources": len(source_counts),
        "previously_verified_records": sum(
            entry["verified_record_count"]
            for entry in entries
        ),
        "records_by_source": source_counts,
        "compatible_records": sum(
            entry["compatible_records"]
            for entry in entries
        ),
        "datasets_requiring_review": sum(
            entry["integration_status"] == "REVIEW_REQUIRED"
            for entry in entries
        ),
        "transfer_approved_datasets": sum(
            entry["transfer_approved"]
            for entry in entries
        ),
        "analytics_approved_datasets": sum(
            entry["analytics_approved"]
            for entry in entries
        ),
        "production_approved_datasets": sum(
            entry["production_approved"]
            for entry in entries
        ),
        "raw_records_included": False,
        "local_paths_included": False,
        "unique_patient_count_established": False,
        "current_integrity_rechecked": False,
        "limitations": [
            "Inventory reflects Step 21.2 verification.",
            "Current source files are not revalidated by this manifest.",
            "Research record counts are not unique patient counts.",
            "Datasets may contain overlapping evidence.",
            "Source permissions require independent verification.",
            "Current agent contract does not support these datasets.",
            "Potential research uses require scientific review.",
        ],
    }