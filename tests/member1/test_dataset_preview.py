import json

import pandas as pd
import pytest

from data_engineering.dataset_preview import (
    generate_preview,
    SAFE_PREVIEW_COLUMNS,
)


@pytest.fixture
def data():
    return pd.DataFrame({
        "organism": ["Escherichia coli"] * 25,
        "antibiotic": ["Amikacin"] * 25,
        "patient_id": ["SYNTHETIC"] * 25,
        "patient_name": ["Synthetic Person"] * 25,
    })


@pytest.mark.parametrize("limit", [0, 1, 5, 10, 20])
def test_preview_limits(data, limit):
    result = generate_preview(
        data,
        preview_rows=limit,
        preview_columns=["organism"],
        disclosure_authorized=True,
    )

    assert result["preview_rows_returned"] == limit


@pytest.mark.parametrize("limit", [-1, 21, 100, True, 2.5, "5"])
def test_invalid_limits(data, limit):
    with pytest.raises(ValueError):
        generate_preview(data, preview_rows=limit)


@pytest.mark.parametrize("column", [
    "patient_id",
    "patient_name",
    "address",
    "phone",
    "email",
    "collection_date",
    "genome_id",
    "record_id",
    "laboratory_id",
])
def test_sensitive_columns_blocked(column):
    data = pd.DataFrame({column: ["PRIVATE"]})

    result = generate_preview(
        data,
        preview_columns=[column],
        disclosure_authorized=True,
    )

    assert result["sample_records"] == []
    assert column in result["blocked_preview_columns"]


@pytest.mark.parametrize("column", sorted(SAFE_PREVIEW_COLUMNS))
def test_default_disclosure_disabled(column):
    data = pd.DataFrame({column: ["synthetic"]})

    result = generate_preview(
        data,
        preview_columns=[column],
    )

    assert result["sample_records"] == []
    assert result["preview_mode"] == "SCHEMA_ONLY"


def test_original_preserved(data):
    original = data.copy(deep=True)

    result = generate_preview(data)

    pd.testing.assert_frame_equal(original, data)
    assert result["values_modified"] == 0
    assert result["records_removed"] == 0


def test_duplicates(data):
    result = generate_preview(data)

    assert result["potential_redundant_records"] == 24


def test_missing_values():
    data = pd.DataFrame({
        "organism": ["Escherichia coli", ""],
        "antibiotic": ["Amikacin", None],
    })

    result = generate_preview(data)

    assert result["total_missing_cells"] == 2
    assert result["completeness_percentage"] == 50


def test_empty_dataset():
    result = generate_preview(
        pd.DataFrame(columns=["organism"])
    )

    assert result["record_count"] == 0
    assert result["completeness_percentage"] is None


def test_json_serialization(data):
    result = generate_preview(data)

    json.dumps(result, allow_nan=False)


def test_approval_safeguards(data):
    result = generate_preview(data)

    assert result["analytics_approved"] is False
    assert result["production_approved"] is False
