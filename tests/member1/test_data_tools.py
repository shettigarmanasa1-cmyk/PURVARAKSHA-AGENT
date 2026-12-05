"""Automated tests for controlled agent-ready data tools."""

import json

import pytest

from data_engineering.data_tools import (
    DATA_TOOLS_VERSION,
    DataTools,
    list_data_tool_definitions,
)


TOOL_NAMES = [
    "get_data_service_status",
    "list_amr_data_sources",
    "get_amr_data_source",
    "get_synthetic_data_quality",
    "get_synthetic_data_provenance",
    "get_synthetic_dataset_summary",
]


SOURCE_IDS = [
    "who_glass",
    "icmr_amrsn",
    "ncdc_nars_net",
    "bvbrc",
    "synthetic_demo",
    "user_upload",
]


SYNTHETIC_TOOLS = [
    "get_synthetic_data_quality",
    "get_synthetic_data_provenance",
    "get_synthetic_dataset_summary",
]


APPROVAL_FIELDS = [
    "analytics_approved",
    "production_approved",
    "repository_ingestion_approved",
    "individual_patient_prediction_eligible",
]


@pytest.fixture
def tools():
    return DataTools()


def test_version():
    assert DATA_TOOLS_VERSION == "1.0.0"


def test_tool_count(tools):
    assert len(tools.list_tools()) == 6


def test_tool_names(tools):
    names = {
        item["name"]
        for item in tools.list_tools()
    }

    assert names == set(TOOL_NAMES)


def test_unique_tool_names(tools):
    definitions = tools.list_tools()

    assert len(definitions) == len({
        item["name"] for item in definitions
    })


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_tool_schema(tools, name):
    definition = next(
        item for item in tools.list_tools()
        if item["name"] == name
    )

    assert definition["description"]

    parameters = definition["parameters"]

    assert parameters["type"] == "object"

    assert parameters["additionalProperties"] is False

    if name == "get_amr_data_source":
        assert parameters["required"] == ["source_id"]

        assert set(
            parameters["properties"]["source_id"]["enum"]
        ) == set(SOURCE_IDS)

    else:
        assert parameters["properties"] == {}
        assert parameters["required"] == []


def test_definition_serialization():
    definitions = list_data_tool_definitions()

    assert json.loads(
        json.dumps(definitions, allow_nan=False)
    ) == definitions


def test_definition_isolation(tools):
    definitions = tools.list_tools()

    definitions[0]["description"] = "modified"

    definitions[0]["parameters"]["properties"]["private"] = {}

    fresh = tools.list_tools()

    assert fresh[0]["description"] != "modified"

    assert (
        "private"
        not in fresh[0]["parameters"]["properties"]
    )


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_successful_execution(tools, name):
    arguments = (
        {"source_id": "who_glass"}
        if name == "get_amr_data_source"
        else {}
    )

    response = tools.execute(name, arguments)

    assert response["success"] is True
    assert response["error"] is None
    assert response["tool_name"] == name
    assert response["data"] is not None


@pytest.mark.parametrize("name", TOOL_NAMES)
def test_response_structure(tools, name):
    arguments = (
        {"source_id": "who_glass"}
        if name == "get_amr_data_source"
        else {}
    )

    response = tools.execute(name, arguments)

    assert set(response) == {
        "tool_name",
        "success",
        "data",
        "error",
        "is_mock",
    }

    assert json.loads(
        json.dumps(response, allow_nan=False)
    ) == response


def test_service_status(tools):
    response = tools.execute(
        "get_data_service_status"
    )

    data = response["data"]

    assert data["service_status"] == "AVAILABLE"

    assert data["supported_formats"] == [
        "csv", "xlsx"
    ]

    assert data["automatic_real_data_ingestion"] is False

    assert data["clinical_use_approved"] is False


def test_catalog_sources(tools):
    response = tools.execute(
        "list_amr_data_sources"
    )

    sources = response["data"]["sources"]

    assert len(sources) == 6

    assert {
        source["source_id"] for source in sources
    } == set(SOURCE_IDS)


@pytest.mark.parametrize("source_id", SOURCE_IDS)
def test_source_metadata(tools, source_id):
    response = tools.execute(
        "get_amr_data_source",
        {"source_id": source_id},
    )

    assert response["success"] is True

    assert response["data"]["source_id"] == source_id


@pytest.mark.parametrize("source_id", SOURCE_IDS)
def test_source_approval_restrictions(tools, source_id):
    response = tools.execute(
        "get_amr_data_source",
        {"source_id": source_id},
    )

    for field in APPROVAL_FIELDS:
        assert response["data"][field] is False


@pytest.mark.parametrize(
    "name",
    [None, 123, True, [], {}],
)
def test_invalid_tool_name(tools, name):
    response = tools.execute(name)

    assert response["success"] is False
    assert response["data"] is None

    assert (
        response["error"]["code"]
        == "INVALID_TOOL_NAME"
    )


@pytest.mark.parametrize(
    "name",
    [
        "",
        "unknown_tool",
        "assess_local_file",
        "read_file",
        "ingest_dataset",
        "../private",
    ],
)
def test_unknown_tool(tools, name):
    response = tools.execute(name)

    assert response["success"] is False

    assert response["error"]["code"] == "UNKNOWN_TOOL"

    assert response["tool_name"] == "unknown"


@pytest.mark.parametrize(
    "arguments",
    [[], "invalid", 123, True],
)
def test_invalid_argument_type(tools, arguments):
    response = tools.execute(
        "get_data_service_status",
        arguments,
    )

    assert response["success"] is False

    assert (
        response["error"]["code"]
        == "INVALID_ARGUMENTS"
    )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"wrong_key": "who_glass"},
        {"source_id": "who_glass", "extra": True},
        {"source_id": "who_glass", "file_path": "private.csv"},
    ],
)
def test_invalid_source_arguments(tools, arguments):
    response = tools.execute(
        "get_amr_data_source",
        arguments,
    )

    assert response["success"] is False

    assert (
        response["error"]["code"]
        == "INVALID_ARGUMENTS"
    )


@pytest.mark.parametrize(
    "source_id",
    [
        None,
        "",
        "unknown",
        123,
        True,
        [],
        {},
        "../private.csv",
        "WHO_GLASS",
    ],
)
def test_invalid_source_identifier(tools, source_id):
    response = tools.execute(
        "get_amr_data_source",
        {"source_id": source_id},
    )

    assert response["success"] is False

    assert response["error"]["code"] == "INVALID_SOURCE"


@pytest.mark.parametrize(
    "name",
    [
        item for item in TOOL_NAMES
        if item != "get_amr_data_source"
    ],
)
def test_unexpected_arguments(tools, name):
    response = tools.execute(
        name,
        {"file_path": "private.csv"},
    )

    assert response["success"] is False

    assert (
        response["error"]["code"]
        == "INVALID_ARGUMENTS"
    )


@pytest.mark.parametrize("name", SYNTHETIC_TOOLS)
def test_synthetic_mock_flag(tools, name):
    response = tools.execute(name)

    assert response["success"] is True
    assert response["is_mock"] is True


@pytest.mark.parametrize(
    "name",
    [
        "get_data_service_status",
        "list_amr_data_sources",
        "get_amr_data_source",
    ],
)
def test_metadata_mock_flag(tools, name):
    arguments = (
        {"source_id": "who_glass"}
        if name == "get_amr_data_source"
        else {}
    )

    response = tools.execute(name, arguments)

    assert response["is_mock"] is False


def test_synthetic_quality(tools):
    response = tools.execute(
        "get_synthetic_data_quality"
    )

    data = response["data"]

    assert data["is_synthetic"] is True

    assert (
        data["quality_status"]
        == "SYNTHETIC_DEMO_STRUCTURALLY_VALIDATED"
    )

    assert (
        data["agent_compatibility"]["compatible_records"]
        == 6
    )

    assert data["raw_records_included"] is False


def test_synthetic_provenance(tools):
    response = tools.execute(
        "get_synthetic_data_provenance"
    )

    data = response["data"]

    assert data["is_synthetic"] is True

    assert data["record_count"] == 6

    assert len(data["payload_sha256"]) == 64

    assert (
        data["integrity_status"]
        == "PAYLOAD_FINGERPRINT_MATCHED"
    )


def test_synthetic_summary(tools):
    response = tools.execute(
        "get_synthetic_dataset_summary"
    )

    data = response["data"]

    assert data["dataset_id"] == "member1_synthetic_demo"

    assert data["synthetic"] is True

    assert data["total_records"] == 6

    assert data["payload_integrity_verified"] is True

    assert data["raw_records_included"] is False

    assert data["repository_ingestion_performed"] is False


def test_synthetic_context(tools):
    data = tools.execute(
        "get_synthetic_dataset_summary"
    )["data"]

    assert data["dataset_context"]["specimen"] == "blood"

    assert (
        data["dataset_context"]["reporting_frequency"]
        == "monthly"
    )

    assert (
        data["dataset_context"]["population_scope"]
        == "synthetic surveillance population"
    )


@pytest.mark.parametrize("name", SYNTHETIC_TOOLS)
@pytest.mark.parametrize("field", APPROVAL_FIELDS)
def test_synthetic_approval_safeguards(
    tools,
    name,
    field,
):
    response = tools.execute(name)

    assert response["data"][field] is False


@pytest.mark.parametrize("name", SYNTHETIC_TOOLS)
def test_raw_payload_not_exposed(tools, name):
    response = tools.execute(name)

    forbidden = {
        "payload",
        "records",
        "raw_data",
        "file_path",
        "source_file",
    }

    assert not forbidden.intersection(
        response["data"]
    )


def test_synthetic_response_consistency(tools):
    summary = tools.execute(
        "get_synthetic_dataset_summary"
    )["data"]

    provenance = tools.execute(
        "get_synthetic_data_provenance"
    )["data"]

    quality = tools.execute(
        "get_synthetic_data_quality"
    )["data"]

    assert (
        summary["total_records"]
        == provenance["record_count"]
        == quality["record_summary"]["assessed_records"]
        == 6
    )

    assert (
        summary["dataset_context"]
        == provenance["dataset_context"]
        == quality["dataset_context"]
    )


def test_response_isolation(tools):
    first = tools.execute(
        "get_synthetic_dataset_summary"
    )

    first["data"]["total_records"] = 999

    first["data"]["limitations"].clear()

    second = tools.execute(
        "get_synthetic_dataset_summary"
    )

    assert second["data"]["total_records"] == 6

    assert second["data"]["limitations"]


def test_source_response_isolation(tools):
    first = tools.execute(
        "get_amr_data_source",
        {"source_id": "who_glass"},
    )

    first["data"]["analytics_approved"] = True

    second = tools.execute(
        "get_amr_data_source",
        {"source_id": "who_glass"},
    )

    assert second["data"]["analytics_approved"] is False


def test_internal_exception_is_controlled(
    tools,
    monkeypatch,
):
    def fail():
        raise RuntimeError(
            "PRIVATE_INTERNAL_ERROR C:/private/data.csv"
        )

    monkeypatch.setattr(
        tools._service,
        "get_service_status",
        fail,
    )

    response = tools.execute(
        "get_data_service_status"
    )

    assert response["success"] is False
    assert response["data"] is None

    assert (
        response["error"]["code"]
        == "DATA_TOOL_EXECUTION_FAILED"
    )

    serialized = json.dumps(response)

    assert "PRIVATE_INTERNAL_ERROR" not in serialized
    assert "C:/private/data.csv" not in serialized


def test_synthetic_service_failure(
    tools,
    monkeypatch,
):
    def fail():
        raise ValueError("PRIVATE_SYNTHETIC_FAILURE")

    monkeypatch.setattr(
        tools._service,
        "get_synthetic_demo",
        fail,
    )

    response = tools.execute(
        "get_synthetic_dataset_summary"
    )

    assert response["success"] is False
    assert response["data"] is None

    assert (
        response["error"]["code"]
        == "DATA_TOOL_EXECUTION_FAILED"
    )

    assert (
        "PRIVATE_SYNTHETIC_FAILURE"
        not in json.dumps(response)
    )


def test_non_serializable_response_rejected(
    tools,
    monkeypatch,
):
    monkeypatch.setattr(
        tools._service,
        "get_service_status",
        lambda: {"invalid": object()},
    )

    response = tools.execute(
        "get_data_service_status"
    )

    assert response["success"] is False

    assert (
        response["error"]["code"]
        == "DATA_TOOL_EXECUTION_FAILED"
    )


def test_nonfinite_response_rejected(
    tools,
    monkeypatch,
):
    monkeypatch.setattr(
        tools._service,
        "get_service_status",
        lambda: {"invalid": float("nan")},
    )

    response = tools.execute(
        "get_data_service_status"
    )

    assert response["success"] is False

    assert (
        response["error"]["code"]
        == "DATA_TOOL_EXECUTION_FAILED"
    )