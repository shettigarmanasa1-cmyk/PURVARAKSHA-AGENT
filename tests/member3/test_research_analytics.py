import numpy as np
import pandas as pd
import pytest

from ml_risk.research_analytics import (
    MODELS,
    aggregate_resistance,
    ast_distribution,
    evaluate_annual_series,
    forecast,
    measurement_inventory,
    performance_metrics,
    reported_indicator_inventory,
)


@pytest.mark.parametrize("model", MODELS)
def test_forecast_range(model):

    result = forecast(
        [2020, 2021, 2022],
        [20, 30, 40],
        2023,
        model,
    )

    assert 0 <= result <= 100


def test_persistence():

    assert forecast(
        [2020, 2021, 2022],
        [20, 30, 40],
        2023,
        "Persistence",
    ) == 40


def test_linear_regression():

    result = forecast(
        [2020, 2021, 2022],
        [20, 30, 40],
        2023,
        "Linear Regression",
    )

    assert result == pytest.approx(50)


def test_nonconsecutive_history():

    with pytest.raises(ValueError):

        forecast(
            [2020, 2022],
            [20, 30],
            2023,
            "Persistence",
        )


def test_invalid_resistance():

    with pytest.raises(ValueError):

        forecast(
            [2020, 2021],
            [20, 120],
            2022,
            "Persistence",
        )


def test_metrics():

    result = performance_metrics(
        [20, 40],
        [22, 38],
    )

    assert result["mae_pp"] == 2
    assert result["rmse_pp"] == 2
    assert result["within_5_pp_percent"] == 100


def test_zero_mape():

    result = performance_metrics(
        [0],
        [5],
    )

    assert result["mape_percent"] is None


def test_holdout_isolation():

    years = [2020, 2021, 2022, 2023, 2024]

    first = evaluate_annual_series(
        years,
        [20, 30, 40, 50, 60],
    )

    second = evaluate_annual_series(
        years,
        [20, 30, 40, 50, 99],
    )

    assert (
        first["selected_model"]
        == second["selected_model"]
    )

    assert (
        first["selected_prediction"]
        == second["selected_prediction"]
    )

    assert (
        first["validation_metrics"]
        == second["validation_metrics"]
    )


def test_insufficient_history():

    with pytest.raises(ValueError):

        evaluate_annual_series(
            [2020, 2021, 2022],
            [20, 30, 40],
        )


def test_aggregate_resistance():

    frame = pd.DataFrame({
        "number_tested": [100, 100],
        "number_resistant": [30, 40],
        "reported_resistance_percentage": [30, 40],
        "primary_research_candidate": [True, False],
    })

    result = aggregate_resistance(frame)

    assert result["evaluated_records"] == 1
    assert result["metrics"]["mae_pp"] == 0
    assert result["predictive_accuracy"] is False


def test_invalid_counts_excluded():

    frame = pd.DataFrame({
        "number_tested": [100],
        "number_resistant": [120],
        "reported_resistance_percentage": [100],
        "primary_research_candidate": [True],
    })

    result = aggregate_resistance(frame)

    assert result["evaluated_records"] == 0


def test_ast_distribution():

    frame = pd.DataFrame({
        "ast_result": ["S", "I", "R", None],
        "genome_id": ["a", "a", "b", "c"],
    })

    result = ast_distribution(frame)

    assert result["recorded_ast_labels"] == {
        "S": 1,
        "I": 1,
        "R": 1,
    }

    assert result["unique_genomes"] == 3
    assert result["clinical_antibiogram"] is False


def test_censored_measurements_excluded():

    frame = pd.DataFrame({
        "measurement_value": [2, 4, 8],
        "measurement_unit": ["mg/L", "mg/L", "mm"],
        "measurement_operator": ["=", ">", "="],
    })

    result = measurement_inventory(
        frame,
        "mg/L",
    )

    assert result["exact_matching_unit_records"] == 1
    assert result["automatic_sir_conversion"] is False


def test_reported_indicators():

    frame = pd.DataFrame({
        "susceptibility_percentage": [
            50, 70, np.nan, 120
        ],
    })

    result = reported_indicator_inventory(
        frame,
        ["susceptibility_percentage"],
    )

    assert result["reported_indicators"][
        "susceptibility_percentage"
    ]["valid_records"] == 2

    assert result["missing_counts_reconstructed"] is False
