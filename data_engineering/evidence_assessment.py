"""Evidence-specific research integration requirements."""

from copy import deepcopy

from data_engineering.research_manifest import (
    list_research_datasets,
    get_research_dataset,
)

EVIDENCE_ASSESSMENT_VERSION = "1.0.0"

_RULES = {
    "bvbrc_sir": {
        "potential_analyses": [
            "genome_linked_ast_distribution",
            "organism_antibiotic_pattern_analysis",
        ],
        "required_verifications": [
            "AST evidence origin",
            "Genome and observation identifiers",
            "Laboratory versus computational evidence",
            "Duplicate and overlapping observations",
            "Breakpoint interpretation",
        ],
        "prohibited_conversions": [
            "Treating genome records as unique patients",
            "Combining laboratory and computational evidence without distinction",
            "Creating unsupported population resistance estimates",
        ],
        "proposed_interface": "genome_linked_ast",
    },
    "bvbrc_mic": {
        "potential_analyses": [
            "mic_distribution",
            "mic_summary_statistics",
        ],
        "required_verifications": [
            "MIC measurement units",
            "Exact versus censored measurements",
            "Testing method",
            "Organism and antibiotic identity",
            "Observation independence",
        ],
        "prohibited_conversions": [
            "Automatic MIC to SIR conversion",
            "Combining incompatible measurement units",
            "Treating censored measurements as exact values",
        ],
        "proposed_interface": "mic_measurements",
    },
    "bvbrc_zone": {
        "potential_analyses": [
            "zone_measurement_distribution",
            "zone_summary_statistics",
        ],
        "required_verifications": [
            "Measurement units",
            "Disk diffusion method",
            "Disk potency",
            "Breakpoint standard",
            "Observation independence",
        ],
        "prohibited_conversions": [
            "Automatic zone to SIR conversion",
            "Combining incompatible testing methods",
        ],
        "proposed_interface": "zone_measurements",
    },
    "who_glass_aggregate": {
        "potential_analyses": [
            "aggregate_resistance_rate",
            "annual_surveillance_comparison",
        ],
        "required_verifications": [
            "Exact resistant counts",
            "Interpretable AST denominator",
            "Country and specimen identity",
            "Pathogen and antibiotic identity",
            "Comparable reporting populations",
        ],
        "prohibited_conversions": [
            "Inventing missing susceptible or intermediate counts",
            "Converting annual records into monthly observations",
            "Treating aggregate records as patient records",
        ],
        "proposed_interface": "aggregate_resistance_counts",
    },
    "who_glass_groups": {
        "potential_analyses": [
            "antibiotic_group_indicator_analysis",
        ],
        "required_verifications": [
            "Antibiotic group definition",
            "Indicator definition",
            "Reporting denominator",
            "Population overlap",
        ],
        "prohibited_conversions": [
            "Treating antibiotic groups as individual antibiotics",
            "Summing overlapping antibiotic group records",
        ],
        "proposed_interface": "antibiotic_group_indicators",
    },
    "who_glass_time_series": {
        "potential_analyses": [
            "annual_reported_indicator_trends",
        ],
        "required_verifications": [
            "Reporting year",
            "Indicator definition",
            "Consistent surveillance population",
            "Temporal coverage",
            "Minimum observations for modelling",
        ],
        "prohibited_conversions": [
            "Artificial monthly interpolation",
            "Unsupported forecasting",
            "Treating reported percentages as exact counts",
        ],
        "proposed_interface": "annual_reported_indicators",
    },
    "icmr_candidates": {
        "potential_analyses": [
            "reported_susceptibility_analysis",
            "reported_intermediate_analysis",
            "annual_surveillance_comparison",
        ],
        "required_verifications": [
            "Reported susceptibility definition",
            "Intermediate category definition",
            "Reporting denominator",
            "Specimen and organism identity",
            "Cross-year breakpoint comparability",
        ],
        "prohibited_conversions": [
            "Automatically calculating resistance as 100 minus susceptibility",
            "Inventing missing intermediate values",
            "Reconstructing exact counts from rounded percentages",
        ],
        "proposed_interface": "susceptibility_indicators",
    },
    "ncdc_candidates": {
        "potential_analyses": [
            "reported_resistance_percentage_analysis",
            "comparable_period_surveillance",
        ],
        "required_verifications": [
            "Reported resistance percentage",
            "Reporting period start and end",
            "Annual versus semiannual coverage",
            "Available denominator",
            "Comparable organism and specimen groups",
        ],
        "prohibited_conversions": [
            "Reconstructing exact counts from rounded percentages",
            "Treating annual and semiannual periods as equivalent",
            "Creating artificial monthly observations",
        ],
        "proposed_interface": "reported_resistance_percentages",
    },
}


def assess_research_evidence(dataset_id):

    entry = get_research_dataset(dataset_id)

    rules = deepcopy(_RULES[dataset_id])

    return {
        "assessment_version": EVIDENCE_ASSESSMENT_VERSION,
        "dataset_id": entry["dataset_id"],
        "source_id": entry["source_id"],
        "previously_verified_records":
            entry["verified_record_count"],
        "evidence_type": entry["evidence_type"],
        "reporting_frequency": entry["reporting_frequency"],
        "assessment_basis": "PREVIOUSLY_VERIFIED_METADATA",
        "assessment_status": "REVIEW_REQUIRED",
        "agent_compatibility": entry["agent_compatibility"],
        "potential_analyses": rules["potential_analyses"],
        "required_verifications": rules["required_verifications"],
        "prohibited_conversions": rules["prohibited_conversions"],
        "proposed_interface": rules["proposed_interface"],
        "interface_implemented": False,
        "approved_analyses": [],
        "authorization_status": "NOT_ESTABLISHED",
        "scientific_validation_status": "NOT_ESTABLISHED",
        "raw_data_assessed": False,
        "current_integrity_rechecked": False,
        "raw_records_included": False,
        "transfer_approved": False,
        "repository_ingestion_approved": False,
        "analytics_approved": False,
        "production_approved": False,
        "clinical_use_approved": False,
        "monthly_forecasting_eligible": False,
        "individual_patient_prediction_eligible": False,
    }


def assess_all_research_evidence():

    return [
        assess_research_evidence(entry["dataset_id"])
        for entry in list_research_datasets()
    ]


def get_evidence_assessment_summary():

    assessments = assess_all_research_evidence()

    return {
        "assessment_version": EVIDENCE_ASSESSMENT_VERSION,
        "total_datasets": len(assessments),
        "previously_verified_records": sum(
            item["previously_verified_records"]
            for item in assessments
        ),
        "datasets_requiring_review": sum(
            item["assessment_status"] == "REVIEW_REQUIRED"
            for item in assessments
        ),
        "proposed_interfaces": sorted({
            item["proposed_interface"]
            for item in assessments
        }),
        "implemented_evidence_interfaces": sum(
            item["interface_implemented"]
            for item in assessments
        ),
        "approved_analyses": sum(
            len(item["approved_analyses"])
            for item in assessments
        ),
        "analytics_approved_datasets": sum(
            item["analytics_approved"]
            for item in assessments
        ),
        "raw_data_assessed": False,
        "raw_records_included": False,
        "limitations": [
            "Assessment is based on previously verified metadata.",
            "Potential analyses are not approved analyses.",
            "Proposed interfaces require team agreement.",
            "Source permissions require independent verification.",
            "Scientific validation remains pending.",
        ],
    }