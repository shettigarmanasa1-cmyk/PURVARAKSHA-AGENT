"""Linear regression with chronological evaluation."""

from datetime import date, timedelta
from statistics import median

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
)

from agent.data_contract import AMRDataset
from ml_risk.common import (
    grouped_rows,
    group_metadata,
    comparability_issue,
    result_envelope,
)
from ml_risk.config import (
    MIN_FORECAST_PERIODS,
    MIN_FORECAST_TRAIN_PERIODS,
)


def bounded_prediction(model, x):
    prediction = model.predict(x)
    return np.clip(prediction, 0.0, 100.0)


def forecast_rows(dataset):
    results = []

    for _, rows in grouped_rows(dataset):
        base = group_metadata(rows)

        issue = comparability_issue(
            rows,
            MIN_FORECAST_PERIODS,
        )

        if issue:
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": issue,
            })
            continue

        dates = [
            date.fromisoformat(row["period"])
            for row in rows
        ]

        x = np.array([
            (day - dates[0]).days
            for day in dates
        ], dtype=float).reshape(-1, 1)

        y = np.array([
            row["resistant_count"]
            / row["tested_count"] * 100
            for row in rows
        ], dtype=float)

        actual = []
        predicted = []
        baseline_predictions = []

        for index in range(
            MIN_FORECAST_TRAIN_PERIODS,
            len(rows),
        ):
            model = LinearRegression()
            model.fit(x[:index], y[:index])

            prediction = bounded_prediction(
                model,
                x[index:index + 1],
            )[0]

            actual.append(float(y[index]))
            predicted.append(float(prediction))

            baseline_predictions.append(
                float(y[index - 1])
            )

        mae = float(
            mean_absolute_error(actual, predicted)
        )

        rmse = float(
            np.sqrt(
                mean_squared_error(actual, predicted)
            )
        )

        baseline_mae = float(
            mean_absolute_error(
                actual,
                baseline_predictions,
            )
        )

        baseline_rmse = float(
            np.sqrt(
                mean_squared_error(
                    actual,
                    baseline_predictions,
                )
            )
        )

        model = LinearRegression()
        model.fit(x, y)

        gaps = [
            (dates[i] - dates[i - 1]).days
            for i in range(1, len(dates))
        ]

        horizon_days = max(
            1,
            round(median(gaps)),
        )

        try:
            next_date = (
                dates[-1]
                + timedelta(days=horizon_days)
            )
        except OverflowError:
            results.append({
                **base,
                "status": "insufficient_data",
                "reason": "Forecast date exceeds supported range.",
            })
            continue

        future_x = np.array([[
            (next_date - dates[0]).days
        ]], dtype=float)

        linear_forecast = float(
            bounded_prediction(model, future_x)[0]
        )

        use_linear = mae < baseline_mae

        selected_forecast = (
            linear_forecast
            if use_linear
            else float(y[-1])
        )

        results.append({
            **base,
            "status": "exploratory_forecast",
            "model": (
                "LinearRegression"
                if use_linear
                else "PersistenceBaseline"
            ),
            "candidate_model": "LinearRegression",
            "latest_period": dates[-1].isoformat(),
            "forecast_period": next_date.isoformat(),
            "forecast_horizon_days": horizon_days,
            "latest_resistance_percentage": round(
                float(y[-1]), 4
            ),
            "predicted_resistance_percentage": round(
                selected_forecast, 4
            ),
            "linear_candidate_prediction": round(
                linear_forecast, 4
            ),
            "predicted_change_percentage_points": round(
                selected_forecast - float(y[-1]), 4
            ),
            "evaluation": {
                "method": "Expanding-window one-step validation",
                "validation_points": len(actual),
                "linear_mae_pp": round(mae, 4),
                "linear_rmse_pp": round(rmse, 4),
                "baseline_mae_pp": round(baseline_mae, 4),
                "baseline_rmse_pp": round(baseline_rmse, 4),
                "linear_beats_baseline": use_linear,
            },
        })

    return results


def forecast_resistance(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    return result_envelope(
        "Linear regression with persistence baseline comparison",
        forecast_rows(dataset),
        [
            "Forecasts require at least six comparable periods.",
            "Validation preserves chronological order.",
            "The forecast horizon uses the median historical gap.",
            "Predictions are bounded between zero and 100 percent.",
            "Model selection uses historical validation MAE.",
            "Selection scores are not independent test estimates.",
            "Prediction intervals are not implemented.",
            "External validation is pending.",
            "Forecasts are exploratory and not clinical predictions.",
        ],
    )
