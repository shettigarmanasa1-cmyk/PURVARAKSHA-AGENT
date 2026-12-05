
"""
PURVARAKSHA - Member 1

Tests for shared missing-value detection
and text normalization.
"""

import pandas as pd
import pytest

from data_engineering.text_utils import (
    is_missing_text,
    clean_text,
    normalize_whitespace,
    normalize_casefold,
    normalize_identifier,
)


@pytest.mark.parametrize(
    "value",
    [
        None,
        float("nan"),
        pd.NA,
        pd.NaT,
        "",
        " ",
        "NaN",
        "None",
        "NULL",
        "<NA>",
        "NA",
        "N/A",
        "unknown",
        " UNKNOWN ",
        "not available",
        "not provided",
        "not reported",
        "not specified",
        "missing",
        "-",
        "not   available"
    ]
)
def test_missing_values(value):

    assert is_missing_text(value)

    assert clean_text(value) == ""

    assert normalize_identifier(value) == ""

    assert normalize_casefold(value) == ""


@pytest.mark.parametrize(
    "value",
    [
        "TEST_GENOME_001",
        "Escherichia coli",
        "Amikacin",
        "India",
        "2023",
        "0",
        0,
        8.0,
        "mg/L",
        "<=",
        "R"
    ]
)
def test_nonmissing_values(value):

    assert not is_missing_text(value)


def test_clean_text_preserves_case():

    assert clean_text(
        " Amikacin "
    ) == "Amikacin"


def test_whitespace_normalization():

    assert normalize_whitespace(
        " Escherichia   coli "
    ) == "Escherichia coli"


def test_casefold_normalization():

    assert normalize_casefold(
        " AMIKACIN "
    ) == "amikacin"


def test_identifier_case_preserved():

    assert normalize_identifier(
        " TEST_Genome_001 "
    ) == "TEST_Genome_001"


def test_identifier_internal_content_preserved():

    assert normalize_identifier(
        " Genome  001 "
    ) == "Genome  001"


def test_zero_not_missing():

    assert clean_text(0) == "0"


def test_numeric_value_preserved_as_text():

    assert clean_text(8.0) == "8.0"


def test_non_scalar_rejected():

    with pytest.raises(TypeError):

        is_missing_text(["India", "Nepal"])
