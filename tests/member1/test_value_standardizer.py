import pandas as pd
import pytest

from data_engineering.value_standardizer import (
    VALUE_MAPS,
    standardize_values,
)


CASES = [
    (column, original, expected)
    for column, mapping in VALUE_MAPS.items()
    for original, expected in mapping.items()
]


@pytest.mark.parametrize("column,original,expected", CASES)
def test_recognized_values(column, original, expected):
    data = pd.DataFrame({column: [original]})
    before = data.copy(deep=True)

    output, report = standardize_values(data)

    assert output.iloc[0][column] == expected
    assert report["values_modified"] == int(original != expected)
    assert report["analytics_approved"] is False

    pd.testing.assert_frame_equal(data, before)


@pytest.mark.parametrize("column", list(VALUE_MAPS))
def test_unknown_values_preserved(column):
    data = pd.DataFrame({column: ["Unrecognized XYZ"]})

    output, report = standardize_values(data)

    pd.testing.assert_frame_equal(data, output)
    assert report["review_count"] == 1


@pytest.mark.parametrize("value", [None, "", " ", float("nan")])
def test_missing_values_preserved(value):
    data = pd.DataFrame({"organism": [value]})

    output, report = standardize_values(data)

    pd.testing.assert_frame_equal(data, output)
    assert report["values_modified"] == 0
    assert report["missing_values_fabricated"] == 0


def test_no_fabricated_resistance():
    data = pd.DataFrame({
        "number_tested": [100],
        "number_susceptible": [60],
    })

    output, report = standardize_values(data)

    assert "number_resistant" not in output.columns
    pd.testing.assert_frame_equal(data, output)


def test_censored_mic_preserved():
    data = pd.DataFrame({
        "mic_value": ["<=4", ">8"],
        "mic_unit": ["ug/ml", "mg/L"],
    })

    output, report = standardize_values(data)

    assert output["mic_value"].tolist() == ["<=4", ">8"]
    assert output["mic_unit"].tolist() == ["mg/L", "mg/L"]


def test_idempotence():
    data = pd.DataFrame({
        "organism": ["E. coli"],
        "ast_result": ["resistant"],
    })

    first, _ = standardize_values(data)
    second, report = standardize_values(first)

    pd.testing.assert_frame_equal(first, second)
    assert report["values_modified"] == 0


def test_duplicate_columns_rejected():
    data = pd.DataFrame(
        [["R", "S"]],
        columns=["ast_result", "ast_result"],
    )

    with pytest.raises(ValueError):
        standardize_values(data)


@pytest.mark.parametrize("value", [None, [], {}, "invalid", 1])
def test_invalid_input(value):
    with pytest.raises(TypeError):
        standardize_values(value)
