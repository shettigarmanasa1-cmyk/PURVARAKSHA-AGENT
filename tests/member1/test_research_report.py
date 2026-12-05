"""Regression tests for research inventory and integration reports."""

import json

import pytest

from data_engineering.research_manifest import (
    list_research_datasets,
    get_research_dataset,
    list_research_datasets_by_source,
    get_research_manifest_summary,
)

from data_engineering.evidence_assessment import (
    assess_research_evidence,
    assess_all_research_evidence,
    get_evidence_assessment_summary,
)

from data_engineering.research_report import (
    build_research_dataset_report,
    build_all_research_reports,
    build_research_integration_report,
)


DATASETS = {
    "bvbrc_sir": 5301,
    "bvbrc_mic": 126,
    "bvbrc_zone": 1369,
    "who_glass_aggregate": 265,
    "who_glass_groups": 70,
    "who_glass_time_series": 6,
    "icmr_candidates": 798,
    "ncdc_candidates": 571,
}

SOURCE_COUNTS = {
    "bvbrc": 6796,
    "who_glass": 341,
    "icmr_amrsn": 798,
    "ncdc_nars_net": 571,
}

APPROVAL_FIELDS = [
    "transfer_approved",
    "repository_ingestion_approved",
    "analytics_approved",
    "production_approved",
    "clinical_use_approved",
    "monthly_forecasting_eligible",
    "individual_patient_prediction_eligible",
]


def test_manifest_inventory():

    entries = list_research_datasets()

    assert len(entries) == 8

    assert {
        entry["dataset_id"]: entry["verified_record_count"]
        for entry in entries
    } == DATASETS


def test_manifest_summary():

    summary = get_research_manifest_summary()

    assert summary["total_datasets"] == 8
    assert summary["total_sources"] == 4
    assert summary["previously_verified_records"] == 8506
    assert summary["records_by_source"] == SOURCE_COUNTS
    assert summary["compatible_records"] == 0


@pytest.mark.parametrize("source_id", SOURCE_COUNTS)
def test_source_lookup(source_id):

    entries = list_research_datasets_by_source(source_id)

    assert sum(
        item["verified_record_count"]
        for item in entries
    ) == SOURCE_COUNTS[source_id]


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_manifest_lookup(dataset_id):

    entry = get_research_dataset(dataset_id)

    assert entry["verified_record_count"] == DATASETS[dataset_id]
    assert entry["current_integrity_rechecked"] is False
    assert entry["agent_compatibility"] == "INCOMPATIBLE"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_manifest_safeguards(dataset_id):

    entry = get_research_dataset(dataset_id)

    for field in APPROVAL_FIELDS:
        assert entry[field] is False

    assert entry["redistribution_approved"] is False
    assert entry["transfer_performed"] is False


def test_manifest_isolation():

    entry = get_research_dataset("bvbrc_sir")

    entry["verified_record_count"] = 0

    assert get_research_dataset(
        "bvbrc_sir"
    )["verified_record_count"] == 5301


def test_evidence_summary():

    summary = get_evidence_assessment_summary()

    assert summary["total_datasets"] == 8
    assert summary["previously_verified_records"] == 8506
    assert len(summary["proposed_interfaces"]) == 8
    assert summary["implemented_evidence_interfaces"] == 0
    assert summary["approved_analyses"] == 0


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_evidence_profile(dataset_id):

    evidence = assess_research_evidence(dataset_id)

    assert evidence["previously_verified_records"] == DATASETS[dataset_id]
    assert evidence["potential_analyses"]
    assert evidence["required_verifications"]
    assert evidence["prohibited_conversions"]
    assert evidence["interface_implemented"] is False
    assert evidence["approved_analyses"] == []
    assert evidence["raw_data_assessed"] is False

    for field in APPROVAL_FIELDS:
        assert evidence[field] is False


def test_evidence_isolation():

    evidence = assess_research_evidence("bvbrc_mic")

    evidence["potential_analyses"].clear()

    assert assess_research_evidence(
        "bvbrc_mic"
    )["potential_analyses"]


def test_evidence_profiles_unique():

    profiles = assess_all_research_evidence()

    assert len({
        item["proposed_interface"]
        for item in profiles
    }) == 8


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_individual_report(dataset_id):

    report = build_research_dataset_report(dataset_id)

    assert report["dataset_id"] == dataset_id

    assert (
        report["record_summary"]["previously_verified_records"]
        == DATASETS[dataset_id]
    )

    assert report["record_summary"]["compatible_records"] == 0

    assert (
        report["record_summary"]["incompatible_records"]
        == DATASETS[dataset_id]
    )

    assert report["report_status"] == "REVIEW_REQUIRED"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_safeguards(dataset_id):

    report = build_research_dataset_report(dataset_id)

    for field in APPROVAL_FIELDS:
        assert report[field] is False

    assert report["approved_analyses"] == []
    assert report["transfer_performed"] is False
    assert report["redistribution_approved"] is False


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_quality_status(dataset_id):

    report = build_research_dataset_report(dataset_id)

    quality = report["quality_summary"]

    assert quality["previous_integrity_status"] == "VERIFIED"
    assert quality["current_integrity_rechecked"] is False
    assert quality["raw_data_reassessed"] is False
    assert quality["authorization_status"] == "NOT_ESTABLISHED"
    assert quality["scientific_validation_status"] == "NOT_ESTABLISHED"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_compatibility(dataset_id):

    report = build_research_dataset_report(dataset_id)

    compatibility = report["compatibility_summary"]

    assert compatibility["current_agent_contract"] == "INCOMPATIBLE"
    assert compatibility["interface_implemented"] is False
    assert compatibility["required_verifications"]
    assert compatibility["prohibited_conversions"]


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_blocking_reasons(dataset_id):

    report = build_research_dataset_report(dataset_id)

    assert set(report["blocking_reasons"]) == {
        "SOURCE_AUTHORIZATION_NOT_ESTABLISHED",
        "SCIENTIFIC_VALIDATION_NOT_ESTABLISHED",
        "CURRENT_AGENT_CONTRACT_INCOMPATIBLE",
        "EVIDENCE_INTERFACE_NOT_IMPLEMENTED",
        "TEAM_INTEGRATION_PENDING",
    }


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_metadata_only(dataset_id):

    report = build_research_dataset_report(dataset_id)

    assert report["raw_records_included"] is False
    assert report["local_paths_included"] is False

    forbidden = {
        "records",
        "raw_data",
        "file_path",
        "payload",
        "source_file",
    }

    def inspect(value):
        if isinstance(value, dict):
            assert not forbidden.intersection(value)
            for item in value.values():
                inspect(item)
        elif isinstance(value, list):
            for item in value:
                inspect(item)

    inspect(report)


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_report_serialization(dataset_id):

    report = build_research_dataset_report(dataset_id)

    assert json.loads(
        json.dumps(report, allow_nan=False)
    ) == report


def test_all_reports():

    reports = build_all_research_reports()

    assert len(reports) == 8

    assert {
        item["dataset_id"] for item in reports
    } == set(DATASETS)


def test_integration_report():

    report = build_research_integration_report()

    assert report["total_datasets"] == 8
    assert report["total_sources"] == 4
    assert report["previously_verified_records"] == 8506
    assert report["compatible_records"] == 0
    assert report["incompatible_records"] == 8506
    assert report["records_by_source"] == SOURCE_COUNTS
    assert report["datasets_requiring_review"] == 8


def test_integration_safeguards():

    report = build_research_integration_report()

    assert report["transfer_approved_datasets"] == 0
    assert report["analytics_approved_datasets"] == 0
    assert report["production_approved_datasets"] == 0
    assert report["repository_ingestion_performed"] is False
    assert report["clinical_use_approved"] is False
    assert report["raw_data_reassessed"] is False
    assert report["current_integrity_rechecked"] is False


def test_integration_serialization():

    report = build_research_integration_report()

    assert json.loads(
        json.dumps(report, allow_nan=False)
    ) == report


def test_report_isolation():

    first = build_research_dataset_report("bvbrc_mic")

    first["potential_analyses"].clear()

    first["record_summary"]["previously_verified_records"] = 0

    second = build_research_dataset_report("bvbrc_mic")

    assert second["potential_analyses"]

    assert second["record_summary"][
        "previously_verified_records"
    ] == 126


@pytest.mark.parametrize(
    "function",
    [
        get_research_dataset,
        assess_research_evidence,
        build_research_dataset_report,
    ],
)
def test_unknown_dataset_rejected(function):

    with pytest.raises(KeyError):
        function("unknown_dataset")


@pytest.mark.parametrize(
    "function",
    [
        get_research_dataset,
        assess_research_evidence,
        build_research_dataset_report,
    ],
)
@pytest.mark.parametrize(
    "value",
    [None, 123, True, [], {}],
)
def test_invalid_dataset_identifier(function, value):

    with pytest.raises(TypeError):
        function(value)


def test_unknown_source_rejected():

    with pytest.raises(KeyError):
        list_research_datasets_by_source("unknown")


def test_mic_conversion_restriction():

    report = build_research_dataset_report("bvbrc_mic")

    assert (
        "Automatic MIC to SIR conversion"
        in report["compatibility_summary"]["prohibited_conversions"]
    )


def test_icmr_conversion_restriction():

    report = build_research_dataset_report("icmr_candidates")

    assert (
        "Automatically calculating resistance as 100 minus susceptibility"
        in report["compatibility_summary"]["prohibited_conversions"]
    )


def test_ncdc_conversion_restriction():

    report = build_research_dataset_report("ncdc_candidates")

    assert (
        "Reconstructing exact counts from rounded percentages"
        in report["compatibility_summary"]["prohibited_conversions"]
    )