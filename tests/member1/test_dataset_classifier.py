"""Automated tests for conservative AMR dataset classification."""

import pandas as pd
import pytest

from data_engineering.dataset_classifier import (
    classify_dataset,
    classify_record,
    has_typed_measurement,
)


BASE = {
    "organism": "Escherichia coli",
    "antibiotic": "Amikacin",
}


@pytest.mark.parametrize(
    "fields,expected",
    [
        (
            {"ast_result": "R"},
            "isolate_level_candidate"
        ),
        (
            {"ast_result": "S"},
            "isolate_level_candidate"
        ),
        (
            {"ast_result": "I"},
            "isolate_level_candidate"
        ),
        (
            {"mic_value": 8},
            "isolate_level_candidate"
        ),
        (
            {"zone_diameter": 20},
            "isolate_level_candidate"
        ),
        (
            {
                "genome_id": "SYN001",
                "ast_result": "R"
            },
            "genome_linked_amr"
        ),
        (
            {
                "genome_id": "SYN001",
                "measurement_type": "MIC",
                "measurement_value": 8,
                "measurement_unit": "mg/L"
            },
            "genome_linked_amr"
        ),
        (
            {
                "genome_id": "SYN001",
                "measurement_type": "ZONE_DIAMETER",
                "measurement_value": 20,
                "measurement_unit": "mm"
            },
            "genome_linked_amr"
        ),
        (
            {
                "number_tested": 100,
                "number_resistant": 40
            },
            "aggregated_count_based"
        ),
        (
            {
                "number_tested": 100,
                "number_resistant": 0
            },
            "aggregated_count_based"
        ),
        (
            {
                "number_tested": 100,
                "number_susceptible": 70
            },
            "aggregated_count_based"
        ),
        (
            {"resistance_percentage": 40},
            "aggregated_percentage_based"
        ),
        (
            {"reported_resistance_percentage": 42.5},
            "aggregated_percentage_based"
        ),
        (
            {"susceptibility_percentage": 70},
            "aggregated_susceptibility_based"
        ),
        (
            {
                "number_tested": 100,
                "reported_resistance_percentage": 42.5
            },
            "aggregated_percentage_based"
        ),
        (
            {
                "number_tested": 100,
                "number_resistant": 40,
                "antibiotic_level": "ANTIBIOTIC_GROUP"
            },
            "aggregated_antibiotic_group"
        ),
        (
            {
                "number_tested": 100,
                "number_resistant": 40,
                "antibiotic_level": "REPORTED_TARGET"
            },
            "aggregated_reported_target"
        ),
        (
            {
                "number_tested": 100,
                "number_susceptible": 70,
                "reported_ast_category": "S"
            },
            "aggregated_susceptibility_intermediate"
        ),
        (
            {
                "number_tested": 100,
                "number_intermediate": 10,
                "reported_ast_category": "I"
            },
            "aggregated_susceptibility_intermediate"
        ),
        (
            {
                "ast_result": "R",
                "number_tested": 100,
                "number_resistant": 40
            },
            "mixed"
        ),
        (
            {
                "genome_id": "SYN001",
                "number_tested": 100,
                "number_resistant": 40
            },
            "mixed"
        ),
        (
            {
                "dataset_type": "aggregated_surveillance",
                "ast_result": "R"
            },
            "mixed"
        ),
        (
            {
                "dataset_type": "genome_linked_amr_phenotype",
                "number_tested": 100,
                "number_resistant": 40
            },
            "mixed"
        ),
        (
            {
                "reported_ast_category": "S",
                "number_tested": 100,
                "number_resistant": 40
            },
            "mixed"
        ),
        (
            {
                "reported_ast_category": "I",
                "resistance_percentage": 40
            },
            "mixed"
        ),
        (
            {"number_tested": 100},
            "unknown"
        ),
        (
            {"genome_id": "SYN001"},
            "unknown"
        ),
        (
            {
                "dataset_type": "genome_linked_amr_phenotype",
                "ast_result": "R"
            },
            "unknown"
        ),
        (
            {"dataset_type": "aggregated_surveillance"},
            "unknown"
        ),
        (
            {},
            "unknown"
        ),
    ]
)
def test_record_classification(fields, expected):

    row = {**BASE, **fields}

    assert classify_record(row) == expected


@pytest.mark.parametrize(
    "measurement_type,value,unit,expected",
    [
        ("MIC", 8, "mg/L", True),
        ("mic", "8", "mg/l", True),
        (" MIC ", "8", " mg/L ", True),
        ("MIC", 0, "mg/L", False),
        ("MIC", -1, "mg/L", False),
        ("MIC", 8, "mm", False),
        ("MIC", "invalid", "mg/L", False),
        ("MIC", float("inf"), "mg/L", False),
        ("MIC", None, "mg/L", False),
        ("MIC", 8, "", False),
        ("ZONE_DIAMETER", 20, "mm", True),
        ("ZONE_DIAMETER", 0, "mm", True),
        ("ZONE_DIAMETER", -1, "mm", False),
        ("ZONE_DIAMETER", 20, "mg/L", False),
        ("ZONE_DIAMETER", "invalid", "mm", False),
        ("UNKNOWN", 20, "mm", False),
        ("NOT_REPORTED", 20, "mm", False),
        ("", 20, "mm", False),
    ]
)
def test_typed_measurement(
    measurement_type,
    value,
    unit,
    expected
):

    row = {
        "measurement_type": measurement_type,
        "measurement_value": value,
        "measurement_unit": unit
    }

    assert has_typed_measurement(row) == expected


def test_empty_dataset():

    result = classify_dataset(pd.DataFrame())

    assert result["dataset_type"] == "unknown"

    assert "EMPTY_DATASET" in (
        result["classification_reasons"]
    )


def test_mixed_dataset():

    data = pd.DataFrame([
        {**BASE, "ast_result": "R"},
        {
            **BASE,
            "number_tested": 100,
            "number_resistant": 40
        }
    ])

    result = classify_dataset(data)

    assert result["dataset_type"] == "mixed"

    assert result["proposed_backend_category"] == "unknown"

    assert result["record_type_counts"] == {
        "aggregated_count_based": 1,
        "isolate_level_candidate": 1
    }


def test_mixed_aggregate_subtypes():

    data = pd.DataFrame([
        {
            **BASE,
            "number_tested": 100,
            "number_resistant": 40
        },
        {
            **BASE,
            "reported_resistance_percentage": 42.5
        }
    ])

    result = classify_dataset(data)

    assert result["dataset_type"] == "mixed"


def test_partially_classified_dataset():

    data = pd.DataFrame([
        {**BASE, "ast_result": "R"},
        BASE
    ])

    result = classify_dataset(data)

    assert result["dataset_type"] == "unknown"

    assert result["unclassified_records"] == 1

    assert "PARTIALLY_UNCLASSIFIED_DATASET" in (
        result["classification_reasons"]
    )


@pytest.mark.parametrize(
    "missing_value",
    [None, "", " ", float("nan"), pd.NA]
)
def test_empty_isolate_fields(missing_value):

    data = pd.DataFrame([{
        **BASE,
        "ast_result": missing_value,
        "mic_value": missing_value,
        "number_tested": 100,
        "number_resistant": 40
    }])

    result = classify_dataset(data)

    assert result["dataset_type"] == (
        "aggregated_count_based"
    )


@pytest.mark.parametrize(
    "missing_field",
    ["organism", "antibiotic"]
)
def test_missing_identifiers(missing_field):

    row = {**BASE, "ast_result": "R"}

    row.pop(missing_field)

    result = classify_dataset(
        pd.DataFrame([row])
    )

    assert result["dataset_type"] == "unknown"


def test_backend_aliases():

    data = pd.DataFrame({
        "Bacteria": ["E. coli"],
        "Antibiotic": ["Amikacin"],
        "AST_Result": ["R"]
    })

    result = classify_dataset(data)

    assert result["dataset_type"] == (
        "isolate_level_candidate"
    )

    assert result["proposed_backend_category"] == (
        "isolate_level"
    )


def test_glass_aliases():

    data = pd.DataFrame({
        "PathogenName": ["E. coli"],
        "AntibioticName": ["Amikacin"],
        "InterpretableAST": [100],
        "Resistant": [40],
        "PercentResistant": [40]
    })

    result = classify_dataset(data)

    assert result["dataset_type"] == (
        "aggregated_count_based"
    )


def test_conflicting_aliases():

    data = pd.DataFrame({
        "organism": ["E. coli"],
        "Bacteria": ["K. pneumoniae"],
        "antibiotic": ["Amikacin"],
        "ast_result": ["R"]
    })

    with pytest.raises(ValueError):

        classify_dataset(data)


def test_ambiguous_column_requires_review():

    data = pd.DataFrame([{
        **BASE,
        "ast_result": "R",
        "value": 8
    }])

    result = classify_dataset(data)

    assert result["proposed_backend_category"] == "unknown"

    assert result["classification_status"] == (
        "REVIEW_REQUIRED"
    )

    assert "value" in result["ambiguous_columns"]


def test_unmapped_metadata_preserved():

    data = pd.DataFrame([{
        **BASE,
        "ast_result": "R",
        "custom_source_reference": "SYN001"
    }])

    result = classify_dataset(data)

    assert result["unmapped_column_count"] >= 1

    assert result["proposed_backend_category"] == "unknown"

    assert result["records_removed"] == 0


@pytest.mark.parametrize(
    "fields",
    [
        {
            "genome_id": "SYN001",
            "ast_result": "R"
        },
        {
            "number_tested": 100,
            "number_resistant": 40,
            "antibiotic_level": "ANTIBIOTIC_GROUP"
        },
        {
            "number_tested": 100,
            "number_resistant": 40,
            "antibiotic_level": "REPORTED_TARGET"
        },
        {
            "number_tested": 100,
            "number_susceptible": 70,
            "reported_ast_category": "S"
        },
    ]
)
def test_special_categories_block_backend(fields):

    result = classify_dataset(
        pd.DataFrame([{**BASE, **fields}])
    )

    assert result["proposed_backend_category"] == "unknown"


def test_original_dataframe_unchanged():

    data = pd.DataFrame([{
        **BASE,
        "record_id": "001",
        "ast_result": "R"
    }])

    original = data.copy(deep=True)

    result = classify_dataset(data)

    pd.testing.assert_frame_equal(
        original,
        data
    )

    assert result["records_removed"] == 0

    assert result["values_modified"] == 0


def test_classification_count_consistency():

    data = pd.DataFrame([
        {**BASE, "ast_result": "R"},
        {**BASE, "ast_result": "S"},
        BASE
    ])

    result = classify_dataset(data)

    assert sum(
        result["record_type_counts"].values()
    ) == len(data)

    assert result["record_count"] == len(data)


def test_invalid_input():

    with pytest.raises(TypeError):

        classify_dataset(["invalid"])


@pytest.mark.parametrize(
    "fields",
    [
        {"ast_result": "R"},
        {"ast_result": "INVALID"},
        {
            "number_tested": 100,
            "number_resistant": 120
        },
        {
            "genome_id": "SYN001",
            "ast_result": "R"
        },
        {
            "reported_resistance_percentage": 40
        },
        {
            "analytics_approved": True,
            "production_approved": True,
            "clinical_isolate_verified": True,
            "ast_result": "R"
        },
        {},
    ]
)
def test_approval_safeguards(fields):

    data = pd.DataFrame([{**BASE, **fields}])

    result = classify_dataset(data)

    assert result["analytics_approved"] is False

    assert result["production_approved"] is False

    assert result["clinical_isolate_verified"] is False

    assert result[
        "individual_patient_prediction_eligible"
    ] is False

    assert result[
        "backend_compatibility_verified"
    ] is False

    assert result["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )

    assert result["authorization_status"] == (
        "NOT_EVALUATED"
    )
