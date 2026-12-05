"""Automated tests for conservative AMR column mapping."""

import pandas as pd
import pytest

from data_engineering.column_mapper import (
    COLUMN_ALIASES,
    ANALYTICS_COLUMN_NAMES,
    AMBIGUOUS_COLUMNS,
    normalize_header,
    build_alias_lookup,
    map_columns,
)


ALIAS_CASES = [
    (alias, canonical)
    for canonical, aliases in COLUMN_ALIASES.items()
    for alias in aliases
]


@pytest.mark.parametrize(
    "alias,canonical",
    ALIAS_CASES
)
def test_supported_aliases(alias, canonical):

    data = pd.DataFrame({
        alias: ["example"]
    })

    mapped, report = map_columns(data)

    assert list(mapped.columns) == [canonical]
    assert mapped[canonical].iloc[0] == "example"
    assert report["values_modified"] == 0


@pytest.mark.parametrize(
    "original,expected",
    [
        ("Bacteria", "bacteria"),
        (" AST_Result ", "ast_result"),
        ("AST Result", "ast_result"),
        ("AST-Result", "ast_result"),
        ("Total Tested", "total_tested"),
        ("MIC VALUE", "mic_value"),
        ("Antibiotic Name", "antibiotic_name"),
    ]
)
def test_header_normalization(original, expected):

    assert normalize_header(original) == expected


def test_alias_configuration():

    lookup = build_alias_lookup()

    for canonical, aliases in COLUMN_ALIASES.items():

        for alias in aliases:

            assert lookup[
                normalize_header(alias)
            ] == canonical


def test_analytics_column_mapping():

    data = pd.DataFrame({
        "Bacteria": ["E. coli"],
        "Antibiotic": ["Amikacin"],
        "AST_Result": ["R"],
        "MIC": [8]
    })

    mapped, report = map_columns(data)

    assert list(mapped.columns) == [
        "organism",
        "antibiotic",
        "ast_result",
        "mic_value"
    ]

    assert report["mapped_column_count"] == 4


def test_aggregate_column_mapping():

    data = pd.DataFrame({
        "PathogenName": ["E. coli"],
        "AntibioticName": ["Amikacin"],
        "InterpretableAST": [100],
        "Resistant": [40],
        "PercentResistant": [40]
    })

    mapped, report = map_columns(data)

    assert list(mapped.columns) == [
        "organism",
        "antibiotic",
        "number_tested",
        "number_resistant",
        "resistance_percentage"
    ]


@pytest.mark.parametrize(
    "first,second",
    [
        ("organism", "Bacteria"),
        ("organism", "PathogenName"),
        ("antibiotic", "AntibioticName"),
        ("number_tested", "Total_Tested"),
        ("number_tested", "InterpretableAST"),
        ("number_resistant", "Resistant"),
        ("ast_result", "ast_category"),
        ("mic_value", "MIC"),
        ("resistance_percentage", "PercentResistant"),
    ]
)
def test_conflicting_aliases(first, second):

    data = pd.DataFrame({
        first: [1],
        second: [2]
    })

    with pytest.raises(
        ValueError,
        match="Conflicting aliases"
    ):

        map_columns(data)


@pytest.mark.parametrize(
    "column",
    sorted(AMBIGUOUS_COLUMNS)
)
def test_ambiguous_column_preservation(column):

    data = pd.DataFrame({
        column: ["example"]
    })

    mapped, report = map_columns(data)

    assert column in mapped.columns
    assert column in report["ambiguous_columns"]

    assert report["mapping_status"] == (
        "REVIEW_REQUIRED"
    )

    assert mapped[column].iloc[0] == "example"


def test_unknown_column_preservation():

    data = pd.DataFrame({
        "custom_lab_reference": ["ABC001"]
    })

    mapped, report = map_columns(data)

    assert mapped[
        "custom_lab_reference"
    ].iloc[0] == "ABC001"

    assert report["unmapped_columns"] == [
        "custom_lab_reference"
    ]


def test_susceptibility_not_resistance():

    data = pd.DataFrame({
        "susceptibility_percentage": [70],
        "resistance_percentage": [20],
        "intermediate_percentage": [10]
    })

    mapped, report = map_columns(data)

    assert mapped[
        "susceptibility_percentage"
    ].iloc[0] == 70

    assert mapped[
        "resistance_percentage"
    ].iloc[0] == 20

    assert mapped[
        "intermediate_percentage"
    ].iloc[0] == 10


def test_reported_percentage_preserved():

    data = pd.DataFrame({
        "number_tested": [100],
        "reported_resistance_percentage": [42.5]
    })

    mapped, report = map_columns(data)

    assert "number_resistant" not in mapped.columns

    assert "resistance_percentage" not in mapped.columns

    assert mapped[
        "reported_resistance_percentage"
    ].iloc[0] == 42.5


def test_specimen_total_not_tested_count():

    data = pd.DataFrame({
        "TotalSpecimenIsolates": [500]
    })

    mapped, report = map_columns(data)

    assert "number_tested" not in mapped.columns

    assert mapped[
        "TotalSpecimenIsolates"
    ].iloc[0] == 500


@pytest.mark.parametrize(
    "column",
    ["AbTargets", "AntibioticGroup", "antibiotic_group"]
)
def test_antibiotic_group_not_individual_drug(column):

    data = pd.DataFrame({
        column: ["example group"]
    })

    mapped, report = map_columns(data)

    assert "antibiotic" not in mapped.columns
    assert column in mapped.columns


def test_provenance_preservation():

    data = pd.DataFrame({
        "Bacteria": ["E. coli"],
        "source_file": ["sample.csv"],
        "source_sha256": ["a" * 64],
        "source_row": [2]
    })

    mapped, report = map_columns(data)

    for column in [
        "source_file",
        "source_sha256",
        "source_row"
    ]:

        assert mapped[column].equals(data[column])


def test_original_dataframe_unchanged():

    data = pd.DataFrame({
        "Bacteria": ["E. coli", "K. pneumoniae"],
        "Antibiotic": ["Amikacin", "Meropenem"],
        "AST_Result": ["S", "R"]
    })

    original = data.copy(deep=True)

    mapped, report = map_columns(data)

    pd.testing.assert_frame_equal(
        original,
        data
    )

    assert mapped.to_numpy().tolist() == (
        original.to_numpy().tolist()
    )

    assert report["records_removed"] == 0
    assert report["values_modified"] == 0


def test_independent_mapped_dataframe():

    data = pd.DataFrame({
        "Bacteria": ["E. coli"]
    })

    mapped, report = map_columns(data)

    mapped.loc[0, "organism"] = "Changed"

    assert data.loc[0, "Bacteria"] == "E. coli"


def test_record_order_preserved():

    data = pd.DataFrame({
        "record_id": ["003", "001", "002"],
        "Bacteria": ["A", "B", "C"]
    })

    mapped, report = map_columns(data)

    assert mapped["record_id"].tolist() == [
        "003", "001", "002"
    ]


def test_index_preserved():

    data = pd.DataFrame(
        {"Bacteria": ["A", "B"]},
        index=[10, 20]
    )

    mapped, report = map_columns(data)

    assert mapped.index.tolist() == [10, 20]


def test_leading_zero_preservation():

    data = pd.DataFrame({
        "record_identifier": ["001", "002"]
    })

    mapped, report = map_columns(data)

    assert mapped["record_id"].tolist() == [
        "001", "002"
    ]


def test_missing_values_preserved():

    data = pd.DataFrame({
        "Bacteria": [None, pd.NA, ""]
    })

    mapped, report = map_columns(data)

    pd.testing.assert_series_equal(
        data["Bacteria"],
        mapped["organism"],
        check_names=False
    )


def test_backend_mapping_proposal():

    data = pd.DataFrame({
        column: [1]
        for column in ANALYTICS_COLUMN_NAMES
    })

    mapped, report = map_columns(data)

    assert report[
        "proposed_analytics_mapping"
    ] == ANALYTICS_COLUMN_NAMES


def test_already_standard_column():

    data = pd.DataFrame({
        "organism": ["E. coli"]
    })

    mapped, report = map_columns(data)

    assert report["column_mappings"][0][
        "mapping_status"
    ] == "ALREADY_STANDARD"


def test_mapping_idempotence():

    data = pd.DataFrame({
        "Bacteria": ["E. coli"],
        "Antibiotic": ["Amikacin"]
    })

    first, _ = map_columns(data)

    second, report = map_columns(first)

    pd.testing.assert_frame_equal(
        first,
        second
    )

    assert report["mapped_column_count"] == 0


@pytest.mark.parametrize(
    "columns",
    [
        ["organism", "Organism"],
        ["organism", " organism "],
        ["AST Result", "AST-Result"],
        ["organism", "organism"]
    ]
)
def test_duplicate_normalized_headers(columns):

    data = pd.DataFrame(
        [["A", "B"]],
        columns=columns
    )

    with pytest.raises(
        ValueError,
        match="Duplicate normalized"
    ):

        map_columns(data)


@pytest.mark.parametrize(
    "column",
    ["", " ", "\t"]
)
def test_empty_header(column):

    data = pd.DataFrame({
        column: ["A"]
    })

    with pytest.raises(
        ValueError,
        match="Empty column"
    ):

        map_columns(data)


def test_nontext_header():

    data = pd.DataFrame({
        123: ["A"]
    })

    with pytest.raises(
        ValueError,
        match="must be text"
    ):

        map_columns(data)


def test_invalid_input():

    with pytest.raises(TypeError):

        map_columns(["sample"])


def test_empty_dataframe():

    data = pd.DataFrame(
        columns=["Bacteria", "Antibiotic"]
    )

    mapped, report = map_columns(data)

    assert mapped.empty
    assert report["record_count"] == 0
    assert report["analytics_approved"] is False


def test_approval_safeguards():

    data = pd.DataFrame({
        "organism": ["E. coli"],
        "antibiotic": ["Amikacin"],
        "ast_result": ["R"]
    })

    mapped, report = map_columns(data)

    assert report["analytics_approved"] is False
    assert report["production_approved"] is False

    assert report["scientific_validation_status"] == (
        "NOT_ESTABLISHED"
    )

    assert report["authorization_status"] == (
        "NOT_EVALUATED"
    )
