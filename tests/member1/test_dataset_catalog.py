"""Automated tests for the metadata-only AMR dataset catalog."""

import json

import pytest

from data_engineering.dataset_catalog import (
    CATALOG_VERSION,
    list_sources,
    get_source,
    filter_sources,
    get_catalog_summary,
)


EXPECTED_SOURCES = {
    "who_glass",
    "icmr_amrsn",
    "ncdc_nars_net",
    "bvbrc",
    "synthetic_demo",
    "user_upload",
}


def test_catalog_version():
    assert CATALOG_VERSION == "1.0.0"


def test_total_sources():
    assert len(list_sources()) == 6


def test_expected_source_ids():
    assert {
        entry["source_id"]
        for entry in list_sources()
    } == EXPECTED_SOURCES


def test_unique_source_ids():
    ids = [
        entry["source_id"]
        for entry in list_sources()
    ]

    assert len(ids) == len(set(ids))


@pytest.mark.parametrize(
    "source_id",
    sorted(EXPECTED_SOURCES),
)
def test_source_retrieval(source_id):
    entry = get_source(source_id)

    assert entry["source_id"] == source_id
    assert entry["name"]
    assert entry["description"]
    assert entry["evidence_type"]


@pytest.mark.parametrize(
    "source_id",
    ["WHO_GLASS", "Who_Glass", " who_glass "],
)
def test_normalized_source_identifier(source_id):
    assert (
        get_source(source_id)["source_id"]
        == "who_glass"
    )


@pytest.mark.parametrize(
    "source_id",
    ["", "unknown", "../dataset", "invalid"],
)
def test_unknown_source(source_id):
    with pytest.raises(KeyError):
        get_source(source_id)


@pytest.mark.parametrize(
    "source_id",
    [None, 123, True, [], {}],
)
def test_invalid_source_type(source_id):
    with pytest.raises(TypeError):
        get_source(source_id)


def test_synthetic_filter():
    entries = filter_sources(synthetic=True)

    assert len(entries) == 1
    assert entries[0]["source_id"] == "synthetic_demo"


def test_non_synthetic_filter():
    entries = filter_sources(synthetic=False)

    assert len(entries) == 5

    assert all(
        entry["is_synthetic"] is False
        for entry in entries
    )


@pytest.mark.parametrize(
    "evidence_type,count",
    [
        ("aggregate_surveillance", 3),
        ("genome_linked_ast", 1),
        ("synthetic_aggregate", 1),
        ("unclassified", 1),
        ("unknown", 0),
    ],
)
def test_evidence_type_filter(evidence_type, count):
    assert len(
        filter_sources(evidence_type=evidence_type)
    ) == count


def test_normalized_evidence_filter():
    assert len(
        filter_sources(
            evidence_type=" AGGREGATE_SURVEILLANCE "
        )
    ) == 3


def test_combined_filters():
    entries = filter_sources(
        evidence_type="aggregate_surveillance",
        synthetic=False,
    )

    assert len(entries) == 3


def test_conflicting_filters():
    assert filter_sources(
        evidence_type="aggregate_surveillance",
        synthetic=True,
    ) == []


def test_no_filters():
    assert filter_sources() == list_sources()


@pytest.mark.parametrize(
    "value",
    [1, 0, "true", "false", [], {}],
)
def test_invalid_synthetic_filter(value):
    with pytest.raises(TypeError):
        filter_sources(synthetic=value)


@pytest.mark.parametrize(
    "value",
    [123, True, [], {}],
)
def test_invalid_evidence_filter(value):
    with pytest.raises(TypeError):
        filter_sources(evidence_type=value)


def test_source_metadata_isolation():
    entry = get_source("who_glass")

    entry["analytics_approved"] = True
    entry["name"] = "Modified name"

    original = get_source("who_glass")

    assert original["analytics_approved"] is False
    assert original["name"] == "WHO GLASS"


def test_list_metadata_isolation():
    entries = list_sources()

    entries[0]["production_approved"] = True
    entries.clear()

    assert len(list_sources()) == 6

    assert all(
        entry["production_approved"] is False
        for entry in list_sources()
    )


def test_filter_metadata_isolation():
    entries = filter_sources(synthetic=True)

    entries[0]["repository_ingestion_approved"] = True

    assert (
        get_source("synthetic_demo")
        ["repository_ingestion_approved"]
        is False
    )


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_approval_safeguards(field):
    assert all(
        entry[field] is False
        for entry in list_sources()
    )


def test_scientific_validation_not_assumed():
    assert all(
        entry["scientific_validation_status"]
        == "NOT_ESTABLISHED"
        for entry in list_sources()
    )


def test_authorization_not_assumed():
    assert all(
        entry["authorization_status"]
        == "NOT_EVALUATED"
        for entry in list_sources()
    )


def test_real_sources_require_review():
    assert all(
        entry["integration_status"] == "REVIEW_REQUIRED"
        for entry in filter_sources(synthetic=False)
    )


def test_real_source_availability_not_assumed():
    assert all(
        entry["availability_status"]
        == "NOT_VERIFIED_IN_AGENT_REPOSITORY"
        for entry in filter_sources(synthetic=False)
    )


def test_synthetic_demo_status():
    entry = get_source("synthetic_demo")

    assert entry["is_synthetic"] is True

    assert (
        entry["integration_status"]
        == "SYNTHETIC_DEMO_SUPPORTED"
    )

    assert (
        entry["availability_status"]
        == "LOCALLY_GENERATED"
    )


def test_user_upload_unclassified():
    assert (
        get_source("user_upload")["evidence_type"]
        == "unclassified"
    )


def test_catalog_summary():
    assert get_catalog_summary() == {
        "catalog_version": "1.0.0",
        "total_sources": 6,
        "synthetic_sources": 1,
        "sources_requiring_review": 5,
        "analytics_approved_sources": 0,
        "production_approved_sources": 0,
        "catalog_contains_raw_records": False,
    }


def test_no_raw_records_in_catalog():
    forbidden_fields = {
        "records",
        "raw_data",
        "patient_id",
        "patient_name",
        "file_path",
        "payload",
    }

    for entry in list_sources():
        assert not (
            forbidden_fields & set(entry)
        )


def test_catalog_json_serialization():
    serialized = json.dumps(list_sources())

    assert json.loads(serialized) == list_sources()


def test_summary_json_serialization():
    summary = get_catalog_summary()

    assert json.loads(
        json.dumps(summary)
    ) == summary