"""Controlled research inventory and compatibility reports."""

from data_engineering.research_manifest import (
    list_research_datasets,
    get_research_dataset,
    get_research_manifest_summary,
)

from data_engineering.evidence_assessment import (
    assess_research_evidence,
)

RESEARCH_REPORT_VERSION = "1.0.0"


def build_research_dataset_report(dataset_id):

    manifest = get_research_dataset(dataset_id)
    evidence = assess_research_evidence(dataset_id)

    if (
        manifest["verified_record_count"]
        != evidence["previously_verified_records"]
    ):
        raise ValueError("Research record count mismatch.")

    if manifest["source_id"] != evidence["source_id"]:
        raise ValueError("Research source mismatch.")

    if (
        manifest["agent_compatibility"]
        != evidence["agent_compatibility"]
    ):
        raise ValueError("Compatibility status mismatch.")

    return {
        "report_version": RESEARCH_REPORT_VERSION,
        "report_status": "REVIEW_REQUIRED",
        "dataset_id": dataset_id,
        "source_id": manifest["source_id"],
        "evidence_type": manifest["evidence_type"],
        "reporting_frequency": manifest["reporting_frequency"],

        "record_summary": {
            "previously_verified_records":
                manifest["verified_record_count"],
            "compatible_records":
                manifest["compatible_records"],
            "incompatible_records":
                manifest["incompatible_records"],
            "unique_patient_count_established": False,
        },

        "quality_summary": {
            "previous_integrity_status":
                manifest["previous_integrity_status"],
            "current_integrity_rechecked": False,
            "raw_data_reassessed": False,
            "scientific_validation_status":
                "NOT_ESTABLISHED",
            "authorization_status":
                "NOT_ESTABLISHED",
        },

        "compatibility_summary": {
            "current_agent_contract":
                manifest["agent_compatibility"],
            "proposed_interface":
                evidence["proposed_interface"],
            "interface_implemented": False,
            "required_verifications":
                evidence["required_verifications"],
            "prohibited_conversions":
                evidence["prohibited_conversions"],
        },

        "potential_analyses":
            evidence["potential_analyses"],

        "approved_analyses": [],

        "blocking_reasons": [
            "SOURCE_AUTHORIZATION_NOT_ESTABLISHED",
            "SCIENTIFIC_VALIDATION_NOT_ESTABLISHED",
            "CURRENT_AGENT_CONTRACT_INCOMPATIBLE",
            "EVIDENCE_INTERFACE_NOT_IMPLEMENTED",
            "TEAM_INTEGRATION_PENDING",
        ],

        "raw_records_included": False,
        "local_paths_included": False,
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

        "limitations": [
            "Report uses previously verified metadata.",
            "Current source files have not been reassessed.",
            "Record counts may include overlapping evidence.",
            "Potential analyses require independent review.",
            "Not suitable for individual clinical decisions.",
        ],
    }


def build_all_research_reports():

    return [
        build_research_dataset_report(entry["dataset_id"])
        for entry in list_research_datasets()
    ]


def build_research_integration_report():

    reports = build_all_research_reports()
    manifest = get_research_manifest_summary()

    total = sum(
        report["record_summary"]["previously_verified_records"]
        for report in reports
    )

    compatible = sum(
        report["record_summary"]["compatible_records"]
        for report in reports
    )

    incompatible = sum(
        report["record_summary"]["incompatible_records"]
        for report in reports
    )

    if total != manifest["previously_verified_records"]:
        raise ValueError("Research inventory mismatch.")

    if compatible + incompatible != total:
        raise ValueError("Compatibility accounting mismatch.")

    return {
        "report_version": RESEARCH_REPORT_VERSION,
        "report_status": "REVIEW_REQUIRED",
        "total_datasets": len(reports),
        "total_sources": manifest["total_sources"],
        "previously_verified_records": total,
        "compatible_records": compatible,
        "incompatible_records": incompatible,
        "records_by_source": manifest["records_by_source"],

        "datasets_requiring_review": sum(
            report["report_status"] == "REVIEW_REQUIRED"
            for report in reports
        ),

        "transfer_approved_datasets": sum(
            report["transfer_approved"]
            for report in reports
        ),

        "analytics_approved_datasets": sum(
            report["analytics_approved"]
            for report in reports
        ),

        "production_approved_datasets": sum(
            report["production_approved"]
            for report in reports
        ),

        "dataset_reports": reports,
        "raw_records_included": False,
        "local_paths_included": False,
        "current_integrity_rechecked": False,
        "raw_data_reassessed": False,
        "unique_patient_count_established": False,
        "scientific_validation_status": "NOT_ESTABLISHED",
        "authorization_status": "NOT_ESTABLISHED",
        "repository_ingestion_performed": False,
        "clinical_use_approved": False,
        "individual_patient_prediction_eligible": False,

        "limitations": [
            "Metadata-only integration report.",
            "Source authorization remains pending.",
            "Scientific review remains pending.",
            "Evidence interfaces require team agreement.",
            "No actual dataset ingestion has occurred.",
        ],
    }