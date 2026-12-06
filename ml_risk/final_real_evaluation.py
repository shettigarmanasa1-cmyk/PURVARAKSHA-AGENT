"""Final exploratory evaluation of real AMR observations."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ml_risk.research_analytics import performance_metrics


REPORTS = Path("data/local/reports")
ROOT = Path("data/local/research")

MODELS = {
    "Persistence": "Persistence",
    "Historical Mean": "Historical Mean",
    "Linear Regression": "Linear Regression",
    "Damped Trend": "Damped Trend",
    "Training-selected model": "selected_prediction",
}


def extended_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    if actual.ndim != 1 or predicted.ndim != 1:
        raise ValueError("One-dimensional observations required.")

    if np.any((actual < 0) | (actual > 100)):
        raise ValueError("Invalid actual resistance.")

    if np.any((predicted < 0) | (predicted > 100)):
        raise ValueError("Invalid predicted resistance.")

    result = performance_metrics(actual, predicted)

    errors = predicted - actual
    absolute_errors = np.abs(errors)

    denominator = np.abs(actual).sum()

    wape = None

    if denominator > 0:
        wape = float(
            absolute_errors.sum()
            / denominator * 100
        )

    smape_denominator = (
        np.abs(actual) + np.abs(predicted)
    )

    smape_values = np.divide(
        200 * absolute_errors,
        smape_denominator,
        out=np.zeros_like(absolute_errors),
        where=smape_denominator > 0,
    )

    result.update({
        "wape_percent": wape,
        "smape_percent": float(smape_values.mean()),
        "mean_signed_error_pp": float(errors.mean()),
        "overpredictions": int((errors > 1e-9).sum()),
        "underpredictions": int((errors < -1e-9).sum()),
        "within_1_pp_count": int(
            (absolute_errors <= 1).sum()
        ),
        "within_5_pp_count": int(
            (absolute_errors <= 5).sum()
        ),
        "within_10_pp_count": int(
            (absolute_errors <= 10).sum()
        ),
        "near_zero_actual_count": int(
            (actual < 1).sum()
        ),
    })

    return result


def error_by_resistance_band(frame):

    bands = [
        ("Below 1%", 0, 1),
        ("1% to below 10%", 1, 10),
        ("10% to below 30%", 10, 30),
        ("30% to below 60%", 30, 60),
        ("60% to 100%", 60, 101),
    ]

    results = []

    for label, lower, upper in bands:

        subset = frame[
            (frame["actual"] >= lower)
            & (frame["actual"] < upper)
        ]

        if subset.empty:
            continue

        results.append({
            "resistance_band": label,
            **extended_metrics(
                subset["actual"],
                subset["selected_prediction"],
            ),
        })

    return results


def load_verified_predictions():

    report = json.loads(
        (
            REPORTS / "day7_final_evaluation.json"
        ).read_text(encoding="utf-8-sig")
    )

    if report.get("synthetic") is not False:
        raise RuntimeError(
            "Day 7 report is not marked real-data."
        )

    inventory = report["dataset_inventory"]

    if len(inventory) != 8:
        raise RuntimeError("Unexpected dataset inventory.")

    total = 0

    for item in inventory:

        files = list(ROOT.rglob(item["dataset"]))

        if len(files) != 1:
            raise RuntimeError(
                f"Missing or duplicate source: {item['dataset']}"
            )

        digest = hashlib.sha256(
            files[0].read_bytes()
        ).hexdigest()

        if digest != item["sha256"]:
            raise RuntimeError(
                f"Dataset changed: {item['dataset']}"
            )

        total += item["records"]

    if total != 8506:
        raise RuntimeError("Unexpected record count.")

    frame = pd.read_csv(
        REPORTS / "day7_real_predictions.csv"
    )

    required = [
        "actual",
        "selected_prediction",
        "organism",
        "antibiotic",
        "specimen_type",
        "test_year",
        "selected_model",
        *MODELS.values(),
    ]

    missing = [
        column for column in required
        if column not in frame.columns
    ]

    if missing:
        raise RuntimeError(
            f"Missing prediction columns: {missing}"
        )

    if len(frame) != 35:
        raise RuntimeError(
            f"Expected 35 holdouts, found {len(frame)}"
        )

    if not frame["test_year"].eq(2024).all():
        raise RuntimeError("Unexpected test year.")

    for column in set(["actual", *MODELS.values()]):

        frame[column] = pd.to_numeric(
            frame[column],
            errors="raise",
        )

        if not np.isfinite(frame[column]).all():
            raise RuntimeError(
                f"Invalid prediction column: {column}"
            )

        if not frame[column].between(0, 100).all():
            raise RuntimeError(
                f"Out-of-range resistance: {column}"
            )

    # Cross-check predictions against Day 7 group results.

    groups = report[
        "expanded_forecasting"
    ]["group_results"]

    if len(groups) != len(frame):
        raise RuntimeError("Group count mismatch.")

    for (_, row), group in zip(
        frame.iterrows(), groups
    ):

        if not np.isclose(
            row["actual"], group["actual"]
        ):
            raise RuntimeError("Actual value mismatch.")

        if not np.isclose(
            row["selected_prediction"],
            group["selected_prediction"],
        ):
            raise RuntimeError("Prediction mismatch.")

        for key, value in group["metadata"].items():

            observed = row[key]

            if value is None and pd.isna(observed):
                continue

            if str(observed) != str(value):
                raise RuntimeError(
                    f"Group metadata mismatch: {key}"
                )

    return frame, report


def main():

    frame, previous = load_verified_predictions()

    print("\n===== REAL DATA INTEGRITY =====")
    print("Dataset files verified: 8")
    print("Research inventory records: 8506")
    print("Existing real-data holdouts: 35")
    print("Synthetic evaluation observations: 0")

    frame["signed_error_pp"] = (
        frame["selected_prediction"]
        - frame["actual"]
    )

    frame["absolute_error_pp"] = (
        frame["signed_error_pp"].abs()
    )

    frame["absolute_percentage_error"] = (
        frame["absolute_error_pp"]
        .div(frame["actual"].replace(0, np.nan))
        * 100
    )

    print("\n===== EXTENDED MODEL PERFORMANCE =====")

    comparison = {}

    for name, column in MODELS.items():

        result = extended_metrics(
            frame["actual"],
            frame[column],
        )

        comparison[name] = result

        print("\nMODEL:", name)

        for key, value in result.items():

            if isinstance(value, float):
                value = round(value, 6)

            print(key, ":", value)

    selected = comparison[
        "Training-selected model"
    ]

    baseline = comparison["Persistence"]

    print("\n===== RESISTANCE BAND ANALYSIS =====")

    bands = error_by_resistance_band(frame)

    for item in bands:

        print(
            item["resistance_band"],
            "| Observations:", item["observations"],
            "| MAE:", round(item["mae_pp"], 4),
            "| MAPE:", item["mape_percent"],
        )

    print("\n===== LARGEST ABSOLUTE ERRORS =====")

    columns = [
        "organism",
        "antibiotic",
        "specimen_type",
        "actual",
        "selected_prediction",
        "absolute_error_pp",
        "absolute_percentage_error",
    ]

    largest = frame.nlargest(
        10, "absolute_error_pp"
    )

    print(
        largest[columns].to_string(index=False)
    )

    print("\n===== NEAR ZERO RESISTANCE ANALYSIS =====")

    near_zero = frame[frame["actual"] < 1]

    print("Observations below 1%:", len(near_zero))

    if not near_zero.empty:

        print(
            near_zero[columns].to_string(index=False)
        )

    print("\n===== MODEL SELECTION DISTRIBUTION =====")

    selection_counts = {
        str(key): int(value)
        for key, value in (
            frame["selected_model"]
            .value_counts()
            .items()
        )
    }

    print(json.dumps(
        selection_counts,
        indent=2,
    ))

    print("\n===== BASELINE COMPARISON =====")

    difference = (
        selected["mae_pp"] - baseline["mae_pp"]
    )

    print(
        "Selected model MAE minus persistence MAE:",
        difference,
    )

    print(
        "Retrospective lowest-MAE model:",
        min(
            comparison,
            key=lambda name:
                comparison[name]["mae_pp"],
        ),
    )

    print(
        "No model is promoted using these test results."
    )

    print("\n===== INDEPENDENT VALIDATION INVENTORY =====")

    inventory = []

    for file in sorted(ROOT.rglob("*.csv")):

        df = pd.read_csv(
            file,
            encoding="utf-8-sig",
            low_memory=False,
        )

        year_column = next(
            (
                column for column in (
                    "reporting_year",
                    "collection_year",
                )
                if column in df.columns
            ),
            None,
        )

        years = []

        if year_column:

            values = pd.to_numeric(
                df[year_column],
                errors="coerce",
            )

            years = sorted({
                int(value)
                for value in values.dropna()
                if np.isfinite(value)
                and value % 1 == 0
                and 1900 <= value <= 2100
            })

        inventory.append({
            "dataset": file.name,
            "records": len(df),
            "years": years,
            "records_after_2024": (
                int((values > 2024).sum())
                if year_column else None
            ),
            "independent_forecast_eligibility":
                "NOT_ESTABLISHED",
        })

        print(
            file.name,
            "| Years:", years,
        )

    print(
        "Later reporting years alone do not establish "
        "compatible independent test data."
    )

    print("\n===== GENERATING FINAL GRAPHS =====")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=[
            f"{row.organism} | {row.antibiotic} | "
            f"{row.specimen_type}"
            for row in largest.itertuples()
        ],
        y=largest["absolute_error_pp"],
        name="Absolute prediction error",
    ))

    fig.update_layout(
        title="Largest real-world forecast errors",
        yaxis_title="Error (percentage points)",
        template="plotly_white",
    )

    fig.write_html(
        str(REPORTS / "day8_largest_errors.html"),
        include_plotlyjs=True,
    )

    fig = go.Figure()

    for metric in (
        "mae_pp",
        "rmse_pp",
    ):

        fig.add_trace(go.Bar(
            x=list(comparison),
            y=[
                result[metric]
                for result in comparison.values()
            ],
            name=metric.upper(),
        ))

    fig.update_layout(
        title="Final real-world model comparison",
        barmode="group",
        yaxis_title="Error (percentage points)",
        template="plotly_white",
    )

    fig.write_html(
        str(REPORTS / "day8_model_comparison.html"),
        include_plotlyjs=True,
    )

    frame.to_csv(
        REPORTS / "day8_detailed_errors.csv",
        index=False,
    )

    report = {
        "project": "PURVARAKSHA AGENT",
        "member": "Member 3",
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "synthetic": False,
        "research_inventory_records": 8506,
        "dataset_count": 8,
        "forecast_holdout_year": 2024,
        "forecast_holdout_observations": len(frame),
        "new_independent_holdout_observations": 0,
        "model_comparison": comparison,
        "selected_model_metrics": selected,
        "resistance_band_analysis": bands,
        "model_selection_distribution": selection_counts,
        "selected_minus_baseline_mae_pp": difference,
        "independent_validation_inventory": inventory,
        "resistance_calculation_agreement": previous[
            "evidence_specific_analytics"
        ]["who_glass_aggregate"],
        "risk_classification_accuracy": None,
        "anomaly_detection_accuracy": None,
        "early_warning_accuracy": None,
        "live_agent_accuracy": None,
        "source_authorization_verified": False,
        "scientific_validation_completed": False,
        "production_approved": False,
        "limitations": [
            "Day 8 reanalyses the existing Day 7 holdout.",
            "No new independent test observations were added.",
            "No synthetic observations were used in evaluation.",
            "Near-zero resistance can inflate MAPE.",
            "WAPE is a complementary metric, not accuracy.",
            "Tolerance agreement is not classification accuracy.",
            "Persistence performed better on the observed MAE.",
            "No model was promoted using holdout performance.",
            "Scientific comparability remains unverified.",
            "Source authorization remains unverified.",
            "Risk and anomaly reference labels remain unavailable.",
            "Live LLM and frontend integration remain pending.",
            "No patient-level clinical predictions were performed.",
        ],
    }

    path = REPORTS / "day8_final_evaluation.json"

    path.write_text(
        json.dumps(
            report,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    lines = [
        "# PURVARAKSHA AGENT",
        "## Final Real-World Research Evaluation",
        "",
        "Status: Exploratory",
        "",
        "Research datasets: 8",
        "Research inventory records: 8506",
        "Forecast holdout observations: 35",
        "New independent observations: 0",
        "Synthetic evaluation observations: 0",
        "",
        "## Selected Model Performance",
        "",
    ]

    for key, value in selected.items():
        lines.append(f"- {key}: {value}")

    lines.extend([
        "",
        "## Model Comparison",
        "",
        "| Model | MAE | RMSE | MAPE | WAPE |",
        "|---|---:|---:|---:|---:|",
    ])

    for name, result in comparison.items():

        def display(value):
            return (
                "N/A" if value is None
                else f"{value:.4f}"
            )

        lines.append(
            f"| {name} | "
            f"{display(result['mae_pp'])} | "
            f"{display(result['rmse_pp'])} | "
            f"{display(result['mape_percent'])} | "
            f"{display(result['wape_percent'])} |"
        )

    lines.extend([
        "",
        "## Limitations",
        "",
    ])

    lines.extend(
        "- " + item
        for item in report["limitations"]
    )

    (
        REPORTS / "day8_final_performance.md"
    ).write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print("\n===== FINAL REAL WORLD METRICS =====")

    for key, value in selected.items():
        print(key, ":", value)

    print("Report:", path)
    print("New independent holdouts: 0")
    print("Synthetic evaluation observations: 0")


if __name__ == "__main__":
    main()
