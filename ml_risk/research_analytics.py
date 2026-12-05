"""Exploratory evidence-specific AMR research analytics.

These functions do not approve clinical or production use.
They do not convert aggregate surveillance into patient records.
"""

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression


MODELS = (
    "Persistence",
    "Historical Mean",
    "Linear Regression",
    "Damped Trend",
)


def numeric(series):

    return pd.to_numeric(
        series,
        errors="coerce",
    ).replace(
        [np.inf, -np.inf],
        np.nan,
    )


def truth_mask(series):

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1"])
    )


def forecast(years, values, target_year, model):

    years = np.asarray(years, dtype=float)
    values = np.asarray(values, dtype=float)

    if len(years) != len(values):
        raise ValueError("Years and values must align.")

    if len(values) < 2:
        raise ValueError("Insufficient observations.")

    if not np.isfinite(years).all():
        raise ValueError("Invalid years.")

    if not np.isfinite(values).all():
        raise ValueError("Invalid resistance values.")

    if not np.all(np.diff(years) == 1):
        raise ValueError("Consecutive annual data required.")

    if target_year != years[-1] + 1:
        raise ValueError("Only next-year prediction supported.")

    if np.any((values < 0) | (values > 100)):
        raise ValueError("Resistance must be between 0 and 100.")

    if model == "Persistence":

        prediction = values[-1]

    elif model == "Historical Mean":

        prediction = values.mean()

    elif model == "Linear Regression":

        estimator = LinearRegression()

        estimator.fit(
            (years - years[0]).reshape(-1, 1),
            values,
        )

        prediction = estimator.predict(
            [[target_year - years[0]]]
        )[0]

    elif model == "Damped Trend":

        recent_change = values[-1] - values[-2]

        prediction = values[-1] + 0.5 * recent_change

    else:

        raise ValueError("Unknown forecasting model.")

    return float(np.clip(prediction, 0, 100))


def performance_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    if len(actual) == 0 or len(actual) != len(predicted):
        raise ValueError("Invalid evaluation observations.")

    if not np.isfinite(actual).all():
        raise ValueError("Invalid actual values.")

    if not np.isfinite(predicted).all():
        raise ValueError("Invalid predicted values.")

    errors = np.abs(actual - predicted)

    nonzero = actual != 0

    mape = None

    if nonzero.any():

        mape = float(
            np.mean(
                errors[nonzero]
                / np.abs(actual[nonzero])
            ) * 100
        )

    return {
        "observations": len(actual),
        "mae_pp": float(errors.mean()),
        "rmse_pp": float(
            np.sqrt(np.mean(errors ** 2))
        ),
        "mape_percent": mape,
        "mape_observations": int(nonzero.sum()),
        "median_absolute_error_pp": float(
            np.median(errors)
        ),
        "maximum_error_pp": float(errors.max()),
        "within_5_pp_percent": float(
            np.mean(errors <= 5) * 100
        ),
        "within_10_pp_percent": float(
            np.mean(errors <= 10) * 100
        ),
    }


def evaluate_annual_series(years, values):

    years = np.asarray(years, dtype=int)
    values = np.asarray(values, dtype=float)

    if len(years) < 5:
        raise ValueError(
            "At least five annual observations required."
        )

    if len(years) != len(values):
        raise ValueError("Mismatched series lengths.")

    if not np.all(np.diff(years) == 1):
        raise ValueError("Non-consecutive annual history.")

    # Final observation is excluded from model selection.

    training_years = years[:-1]
    training_values = values[:-1]

    validation = {}

    for model in MODELS:

        actual = []
        predicted = []

        for index in range(3, len(training_years)):

            actual.append(training_values[index])

            predicted.append(
                forecast(
                    training_years[:index],
                    training_values[:index],
                    training_years[index],
                    model,
                )
            )

        validation[model] = performance_metrics(
            actual,
            predicted,
        )

    # Prefer persistence when validation errors are tied.

    selected = min(
        MODELS,
        key=lambda model: (
            validation[model]["mae_pp"],
            model != "Persistence",
            MODELS.index(model),
        ),
    )

    predictions = {
        model: forecast(
            training_years,
            training_values,
            years[-1],
            model,
        )
        for model in MODELS
    }

    return {
        "training_years": training_years.tolist(),
        "test_year": int(years[-1]),
        "actual": float(values[-1]),
        "selected_model": selected,
        "selected_prediction": predictions[selected],
        "model_predictions": predictions,
        "validation_metrics": validation,
        "evaluation_status": "EXPLORATORY",
        "scientific_validation": "NOT_ESTABLISHED",
    }


def aggregate_resistance(df):

    tested = numeric(df["number_tested"])
    resistant = numeric(df["number_resistant"])

    reported = numeric(
        df["reported_resistance_percentage"]
    )

    valid = (
        truth_mask(df["primary_research_candidate"])
        & tested.notna()
        & resistant.notna()
        & (tested > 0)
        & (resistant >= 0)
        & (resistant <= tested)
        & (tested % 1 == 0)
        & (resistant % 1 == 0)
        & reported.between(0, 100)
    )

    calculated = (
        resistant[valid] / tested[valid] * 100
    )

    if not valid.any():

        return {
            "status": "INSUFFICIENT_DATA",
            "evaluated_records": 0,
        }

    errors = (
        calculated - reported[valid]
    ).abs()

    return {
        "status": "EXPLORATORY",
        "evaluated_records": int(valid.sum()),
        "excluded_records": int((~valid).sum()),
        "metrics": performance_metrics(
            reported[valid],
            calculated,
        ),
        "agreement_within_0_1_pp_percent": float(
            np.mean(errors <= 0.1 + 1e-9) * 100
        ),
        "predictive_accuracy": False,
    }


def ast_distribution(df):

    labels = (
        df["ast_result"]
        .fillna("MISSING")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    counts = {
        label: int((labels == label).sum())
        for label in ("S", "I", "R")
    }

    return {
        "records": len(df),
        "recorded_ast_labels": counts,
        "other_or_missing": (
            len(df) - sum(counts.values())
        ),
        "unique_genomes": (
            int(df["genome_id"].nunique())
            if "genome_id" in df.columns
            else None
        ),
        "population_resistance_estimate": False,
        "clinical_antibiogram": False,
        "status": "DESCRIPTIVE_ONLY",
    }


def measurement_inventory(df, expected_unit):

    values = numeric(df["measurement_value"])

    units = (
        df["measurement_unit"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    operators = (
        df["measurement_operator"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    valid = (
        values.notna()
        & (values >= 0)
        & (units == expected_unit.lower())
        & operators.isin(["=", "=="])
    )

    return {
        "records": len(df),
        "exact_matching_unit_records": int(valid.sum()),
        "excluded_records": int((~valid).sum()),
        "expected_unit": expected_unit,
        "status": "DESCRIPTIVE_INVENTORY",
        "automatic_sir_conversion": False,
    }


def reported_indicator_inventory(df, columns):

    results = {}

    for column in columns:

        if column not in df.columns:
            continue

        values = numeric(df[column])

        valid = values.between(0, 100)

        results[column] = {
            "valid_records": int(valid.sum()),
            "missing_or_invalid": int((~valid).sum()),
        }

    return {
        "records": len(df),
        "reported_indicators": results,
        "missing_counts_reconstructed": False,
        "status": "DESCRIPTIVE_ONLY",
    }
