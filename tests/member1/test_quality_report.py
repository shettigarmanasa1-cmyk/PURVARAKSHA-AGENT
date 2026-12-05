"""Automated tests for controlled dataset quality reports."""

import json

import pandas as pd
import pytest

from data_engineering import quality_report

from data_engineering.quality_report import (
    QUALITY_REPORT_VERSION,
    build_quality_report,
    build_synthetic_quality_report,
)


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "Bacteria": [
            "Escherichia coli",
            "Escherichia coli",
            "Klebsiella pneumoniae",
            "Klebsiella pneumoniae",
        ],
        "Antibiotic": [
            "Amikacin",
            "Amikacin",
            "Ciprofloxacin",
            "Ciprofloxacin",
        ],
        "AST_Result": ["R", "S", "I", "R"],
        "Year": [2023, 2023, 2024, 2024],
        "Country": ["Private Test Region"] * 4,
    })


@pytest.fixture
def upload_report(sample_data):
    return build_quality_report(sample_data)


@pytest.fixture
def synthetic_report():
    return build_synthetic_quality_report()


def test_quality_report_version():
    assert QUALITY_REPORT_VERSION == "1.0.0"


def test_default_source(upload_report):
    assert upload_report["source_id"] == "user_upload"


@pytest.mark.parametrize(
    "source_id",
    [
        "who_glass",
        "icmr_amrsn",
        "ncdc_nars_net",
        "bvbrc",
        "user_upload",
    ],
)
def test_supported_sources(sample_data, source_id):
    report = build_quality_report(
        sample_data,
        source_id=source_id,
    )

    assert report["source_id"] == source_id

    assert (
        report["source_attribution_status"]
        == "DECLARED_NOT_VERIFIED"
    )


def test_normalized_source_identifier(sample_data):
    report = build_quality_report(
        sample_data,
        source_id=" WHO_GLASS ",
    )

    assert report["source_id"] == "who_glass"


@pytest.mark.parametrize(
    "source_id",
    ["unknown", "", "../private"],
)
def test_unknown_source(sample_data, source_id):
    with pytest.raises(KeyError):
        build_quality_report(
            sample_data,
            source_id=source_id,
        )


@pytest.mark.parametrize(
    "source_id",
    [None, 123, True, [], {}],
)
def test_invalid_source_type(sample_data, source_id):
    with pytest.raises(TypeError):
        build_quality_report(
            sample_data,
            source_id=source_id,
        )


@pytest.mark.parametrize(
    "value",
    [None, [], {}, "invalid", 123, True],
)
def test_invalid_dataframe(value):
    with pytest.raises(TypeError):
        build_quality_report(value)


def test_duplicate_columns_rejected():
    data = pd.DataFrame(
        [["R", "S"]],
        columns=["AST_Result", "AST_Result"],
    )

    with pytest.raises(ValueError):
        build_quality_report(data)


@pytest.mark.parametrize(
    "source_id",
    [
        "synthetic_demo",
        "SYNTHETIC_DEMO",
        " synthetic_demo ",
    ],
)
def test_external_synthetic_impersonation(
    sample_data,
    source_id,
):
    with pytest.raises(ValueError):
        build_quality_report(
            sample_data,
            source_id=source_id,
        )


def test_uploaded_data_requires_review(upload_report):
    assert (
        upload_report["quality_status"]
        == "REVIEW_REQUIRED"
    )


def test_uploaded_data_origin(upload_report):
    assert (
        upload_report["data_origin"]
        == "user_supplied_dataframe"
    )


def test_record_count_preserved(upload_report):
    summary = upload_report["record_summary"]

    assert summary["input_records"] == 4
    assert summary["assessed_records"] == 4
    assert summary["records_removed"] == 0
    assert summary["records_added"] == 0


def test_column_count_preserved(upload_report):
    summary = upload_report["record_summary"]

    assert summary["input_columns"] == 5
    assert summary["assessed_columns"] == 5


def test_original_dataframe_preserved(sample_data):
    original = sample_data.copy(deep=True)

    report = build_quality_report(sample_data)

    pd.testing.assert_frame_equal(
        original,
        sample_data,
    )

    assert report["original_data_preserved"] is True


def test_dataset_classification(upload_report):
    assert (
        upload_report["dataset_type"]
        == "isolate_level_candidate"
    )


def test_pipeline_status(upload_report):
    assert (
        upload_report["pipeline_status"]
        == "REVIEW_REQUIRED"
    )


def test_reporting_frequency_not_invented(upload_report):
    assert (
        upload_report["reporting_frequency"]
        == "unknown"
    )


def test_incompatible_records_reported(upload_report):
    compatibility = upload_report["agent_compatibility"]

    assert compatibility["status"] == "INCOMPATIBLE"
    assert compatibility["compatible_records"] == 0
    assert compatibility["incompatible_records"] == 4


def test_compatibility_count_consistency(upload_report):
    compatibility = upload_report["agent_compatibility"]

    assert (
        compatibility["compatible_records"]
        + compatibility["incompatible_records"]
        == upload_report["record_summary"]["input_records"]
    )


def test_raw_record_values_not_exposed(upload_report):
    serialized = json.dumps(upload_report)

    for value in [
        "Escherichia coli",
        "Klebsiella pneumoniae",
        "Amikacin",
        "Ciprofloxacin",
        "Private Test Region",
    ]:
        assert value not in serialized


def test_sensitive_extra_columns_not_exposed(sample_data):
    data = sample_data.copy(deep=True)

    data["patient_id"] = [
        "PRIVATE-ID-001",
        "PRIVATE-ID-002",
        "PRIVATE-ID-003",
        "PRIVATE-ID-004",
    ]

    data["file_path"] = [
        "C:/private/restricted.csv"
    ] * len(data)

    report = build_quality_report(data)

    serialized = json.dumps(report)

    assert "PRIVATE-ID-" not in serialized
    assert "C:/private/restricted.csv" not in serialized


def test_no_raw_record_fields(upload_report):
    forbidden = {
        "records",
        "raw_data",
        "preview",
        "file_path",
        "source_file",
        "patient_id",
        "payload",
    }

    assert not forbidden.intersection(upload_report)


def test_privacy_flags(upload_report):
    assert upload_report["raw_records_included"] is False
    assert upload_report["file_paths_included"] is False


def test_upload_limitations(upload_report):
    assert upload_report["limitations"]

    assert (
        "Not intended for individual patient prediction."
        in upload_report["limitations"]
    )


def test_upload_json_serialization(upload_report):
    serialized = json.dumps(
        upload_report,
        allow_nan=False,
    )

    assert json.loads(serialized) == upload_report


def test_upload_report_isolation(sample_data):
    first = build_quality_report(sample_data)

    first["record_summary"]["input_records"] = 999
    first["limitations"].clear()

    second = build_quality_report(sample_data)

    assert second["record_summary"]["input_records"] == 4
    assert second["limitations"]


def test_unrecognized_pipeline_labels_are_controlled(
    monkeypatch,
    sample_data,
):
    def fake_assessment(data, **kwargs):
        return data.copy(deep=True), {
            "pipeline_status": "PRIVATE_STATUS",
            "dataset_type": "PRIVATE_TYPE",
            "reporting_frequency": "PRIVATE_FREQUENCY",
            "records_removed": 0,
            "records_added": 0,
        }

    monkeypatch.setattr(
        quality_report,
        "assess_dataframe",
        fake_assessment,
    )

    report = build_quality_report(sample_data)

    assert report["pipeline_status"] == "UNKNOWN"
    assert report["dataset_type"] == "UNKNOWN"
    assert report["reporting_frequency"] == "UNKNOWN"


def test_unexpected_record_removal_rejected(
    monkeypatch,
    sample_data,
):
    def fake_assessment(data, **kwargs):
        return data.iloc[:-1].copy(), {}

    monkeypatch.setattr(
        quality_report,
        "assess_dataframe",
        fake_assessment,
    )

    with pytest.raises(ValueError):
        build_quality_report(sample_data)


def test_synthetic_source(synthetic_report):
    assert synthetic_report["source_id"] == "synthetic_demo"
    assert synthetic_report["is_synthetic"] is True


def test_synthetic_origin(synthetic_report):
    assert (
        synthetic_report["source_attribution_status"]
        == "INTERNAL_GENERATOR"
    )

    assert (
        synthetic_report["data_origin"]
        == "internally_generated_demo"
    )


def test_synthetic_quality_status(synthetic_report):
    assert (
        synthetic_report["quality_status"]
        == "SYNTHETIC_DEMO_STRUCTURALLY_VALIDATED"
    )


def test_synthetic_record_count(synthetic_report):
    summary = synthetic_report["record_summary"]

    assert summary["input_records"] == 6
    assert summary["assessed_records"] == 6
    assert summary["records_removed"] == 0
    assert summary["records_added"] == 0


def test_synthetic_record_compatibility(synthetic_report):
    compatibility = synthetic_report["agent_compatibility"]

    assert (
        compatibility["status"]
        == "STRUCTURAL_CONTRACT_MATCH"
    )

    assert compatibility["compatible_records"] == 6
    assert compatibility["incompatible_records"] == 0
    assert compatibility["duplicate_records"] == 0


def test_synthetic_context(synthetic_report):
    context = synthetic_report["dataset_context"]

    assert context["specimen"] == "blood"
    assert context["reporting_frequency"] == "monthly"

    assert (
        context["population_scope"]
        == "synthetic surveillance population"
    )


def test_synthetic_payload_candidate(synthetic_report):
    assert (
        synthetic_report["synthetic_payload_candidate"]
        is True
    )

    assert synthetic_report["blocking_reasons"] == []


def test_synthetic_original_data_preserved(synthetic_report):
    assert synthetic_report["original_data_preserved"] is True


def test_synthetic_privacy_flags(synthetic_report):
    assert synthetic_report["raw_records_included"] is False
    assert synthetic_report["file_paths_included"] is False


def test_synthetic_limitations(synthetic_report):
    assert (
        "Not evidence of real antimicrobial resistance."
        in synthetic_report["limitations"]
    )


def test_synthetic_json_serialization(synthetic_report):
    serialized = json.dumps(
        synthetic_report,
        allow_nan=False,
    )

    assert json.loads(serialized) == synthetic_report


def test_synthetic_report_isolation():
    first = build_synthetic_quality_report()

    first["dataset_context"]["specimen"] = "modified"
    first["blocking_reasons"].append("modified")

    second = build_synthetic_quality_report()

    assert second["dataset_context"]["specimen"] == "blood"
    assert second["blocking_reasons"] == []


def test_invalid_synthetic_data_requires_review(monkeypatch):
    data, metadata = quality_report.generate_synthetic_demo()

    data = data.copy(deep=True)

    data.loc[data.index[0], "number_resistant"] = -1

    monkeypatch.setattr(
        quality_report,
        "generate_synthetic_demo",
        lambda: (data, metadata),
    )

    report = build_synthetic_quality_report()

    assert report["quality_status"] == "REVIEW_REQUIRED"

    assert report["synthetic_payload_candidate"] is False
    assert report["blocking_reasons"]


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_upload_approval_safeguards(upload_report, field):
    assert upload_report[field] is False


@pytest.mark.parametrize(
    "field",
    [
        "analytics_approved",
        "production_approved",
        "repository_ingestion_approved",
        "individual_patient_prediction_eligible",
    ],
)
def test_synthetic_approval_safeguards(synthetic_report, field):
    assert synthetic_report[field] is False


def test_scientific_validation_not_assumed(
    upload_report,
    synthetic_report,
):
    for report in [upload_report, synthetic_report]:
        assert (
            report["scientific_validation_status"]
            == "NOT_ESTABLISHED"
        )


def test_authorization_not_assumed(
    upload_report,
    synthetic_report,
):
    for report in [upload_report, synthetic_report]:
        assert (
            report["authorization_status"]
            == "NOT_EVALUATED"
        )