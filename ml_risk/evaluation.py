"""Independent final-period forecast evaluation."""

from datetime import date

import numpy as np
from sklearn.linear_model import LinearRegression

from ml_risk.common import (
    grouped_rows,
    group_metadata,
    comparability_issue,
)


def evaluate_forecasts(dataset):
    results = []

    for _, rows in grouped_rows(dataset):
        base = group_metadata(rows)

        issue = comparability_issue(rows, 7)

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

        train_x = x[:-1]
        train_y = y[:-1]

        validation_actual = []
        validation_linear = []
        validation_baseline = []

        for index in range(3, len(train_y)):
            model = LinearRegression()

            model.fit(
                train_x[:index],
                train_y[:index],
            )

            prediction = float(
                np.clip(
                    model.predict(
                        train_x[index:index + 1]
                    )[0],
                    0,
                    100,
                )
            )

            validation_actual.append(
                float(train_y[index])
            )

            validation_linear.append(prediction)

            validation_baseline.append(
                float(train_y[index - 1])
            )

        actual = np.array(validation_actual)

        linear_mae = float(
            np.mean(
                np.abs(
                    actual - validation_linear
                )
            )
        )

        baseline_mae = float(
            np.mean(
                np.abs(
                    actual - validation_baseline
                )
            )
        )

        use_linear = linear_mae < baseline_mae

        model = LinearRegression()
        model.fit(train_x, train_y)

        linear_prediction = float(
            np.clip(
                model.predict(x[-1:])[0],
                0,
                100,
            )
        )

        baseline_prediction = float(train_y[-1])

        prediction = (
            linear_prediction
            if use_linear
            else baseline_prediction
        )

        actual_final = float(y[-1])

        results.append({
            **base,
            "status": "evaluated",
            "method": "Final-period holdout",
            "training_period_count": len(train_y),
            "selection_validation_points": len(actual),
            "selection_linear_mae_pp": round(
                linear_mae, 4
            ),
            "selection_baseline_mae_pp": round(
                baseline_mae, 4
            ),
            "selected_model": (
                "LinearRegression"
                if use_linear
                else "PersistenceBaseline"
            ),
            "holdout_period": dates[-1].isoformat(),
            "actual_resistance_percentage": round(
                actual_final, 4
            ),
            "predicted_resistance_percentage": round(
                prediction, 4
            ),
            "absolute_error_pp": round(
                abs(actual_final - prediction), 4
            ),
            "linear_holdout_error_pp": round(
                abs(actual_final - linear_prediction), 4
            ),
            "baseline_holdout_error_pp": round(
                abs(actual_final - baseline_prediction), 4
            ),
        })

    evaluated = [
        row
        for row in results
        if row["status"] == "evaluated"
    ]

    errors = [
        row["absolute_error_pp"]
        for row in evaluated
    ]

    return {
        "method": (
            "Chronological model selection with "
            "untouched final-period holdout"
        ),
        "dataset_id": dataset.dataset_id,
        "synthetic": dataset.is_synthetic,
        "evaluated_group_count": len(evaluated),
        "insufficient_group_count": (
            len(results) - len(evaluated)
        ),
        "holdout_mae_pp": (
            round(float(np.mean(errors)), 4)
            if errors
            else None
        ),
        "holdout_rmse_pp": (
            round(
                float(
                    np.sqrt(
                        np.mean(np.square(errors))
                    )
                ),
                4,
            )
            if errors
            else None
        ),
        "results": results,
        "limitations": [
            "At least seven comparable periods are required.",
            "Final period is excluded from model selection.",
            "One holdout observation per group is evaluated.",
            "Aggregate errors weight evaluated groups equally.",
            "External forecasting validity is not established.",
            "Results are not individual clinical predictions.",
        ],
    }
