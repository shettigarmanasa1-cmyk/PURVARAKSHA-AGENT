"""Run local exploratory real-world AMR evaluation."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ml_risk.research_analytics import (
    MODELS,
    aggregate_resistance,
    ast_distribution,
    evaluate_annual_series,
    forecast,
    measurement_inventory,
    numeric,
    performance_metrics,
    reported_indicator_inventory,
    truth_mask,
)


ROOT = Path("data/local/research")
REPORTS = Path("data/local/reports")


def read_dataset(filename):

    matches = list(ROOT.rglob(filename))

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one dataset: {filename}"
        )

    return pd.read_csv(
        matches[0],
        encoding="utf-8-sig",
        low_memory=False,
    )


def main():

    REPORTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    files = sorted(ROOT.rglob("*.csv"))

    if len(files) != 8:
        raise RuntimeError(
            f"Expected 8 datasets, found {len(files)}"
        )

    inventory = []

    for file in files:

        frame = pd.read_csv(
            file,
            encoding="utf-8-sig",
            low_memory=False,
        )

        inventory.append({
            "dataset": file.name,
            "records": len(frame),
            "sha256": hashlib.sha256(
                file.read_bytes()
            ).hexdigest(),
        })

    total_records = sum(
        item["records"]
        for item in inventory
    )

    if total_records != 8506:
        raise RuntimeError(
            f"Unexpected inventory size: {total_records}"
        )

    print("\n===== REAL DATA INVENTORY =====")
    print("Datasets:", len(inventory))
    print("Research records:", total_records)
    print("Synthetic evaluation records: 0")

    aggregate = read_dataset(
        "who_glass_aggregate_research.csv"
    )

    groups = read_dataset(
        "who_glass_group_indicators.csv"
    )

    sir = read_dataset(
        "bvbrc_standardized_sir_research.csv"
    )

    mic = read_dataset(
        "bvbrc_standardized_exact_mic_research.csv"
    )

    zone = read_dataset(
        "bvbrc_standardized_zone_research.csv"
    )

    icmr = read_dataset(
        "icmr_multi_year_structural_candidates.csv"
    )

    ncdc = read_dataset(
        "ncdc_standardized_research_candidates.csv"
    )

    # Keep the overlapping time-series export separate.

    time_series = read_dataset(
        "who_glass_time_series.csv"
    )

    previous = json.loads(
        (
            REPORTS / "day6_final_evaluation.json"
        ).read_text(encoding="utf-8-sig")
    )

    if previous.get("synthetic") is not False:
        raise RuntimeError(
            "Day 6 report is not marked real-data."
        )

    print("\n===== STRUCTURAL COMPARABILITY SCREEN =====")

    keys = [
        "source_id",
        "country",
        "organism",
        "antibiotic",
        "specimen_type",
        "age_group",
        "antibiotic_level",
        "reporting_frequency",
    ]

    required = keys + [
        "reporting_year",
        "number_tested",
        "number_resistant",
        "reported_resistance_percentage",
        "primary_research_candidate",
        "overlap_status",
    ]

    missing = [
        column
        for column in required
        if column not in aggregate.columns
    ]

    if missing:
        raise RuntimeError(
            f"Missing WHO GLASS columns: {missing}"
        )

    work = aggregate.copy()

    work["_year"] = numeric(
        work["reporting_year"]
    )

    work["_value"] = numeric(
        work["reported_resistance_percentage"]
    )

    work["_tested"] = numeric(
        work["number_tested"]
    )

    work["_resistant"] = numeric(
        work["number_resistant"]
    )

    valid = (
        truth_mask(
            work["primary_research_candidate"]
        )
        & work["overlap_status"].isin([
            "UNIQUE_RECORD",
            "PRIMARY_RECORD_SELECTED",
        ])
        & work["reporting_frequency"]
            .astype(str)
            .str.lower()
            .eq("annual")
        & work["antibiotic_level"]
            .eq("INDIVIDUAL_ANTIBIOTIC")
        & work["_year"].between(1900, 2026)
        & (work["_year"] % 1 == 0)
        & work["_value"].between(0, 100)
        & (work["_tested"] >= 30)
        & (work["_resistant"] >= 0)
        & (
            work["_resistant"]
            <= work["_tested"]
        )
        & (work["_tested"] % 1 == 0)
        & (work["_resistant"] % 1 == 0)
    )

    for column in (
        "source_id",
        "country",
        "organism",
        "antibiotic",
        "specimen_type",
    ):

        valid &= (
            work[column].notna()
            & work[column]
                .astype(str)
                .str.strip()
                .ne("")
        )

    # Do not interpret explicitly named group indicators
    # as individual antibiotic measurements.

    group_like = (
        work["antibiotic"]
        .astype(str)
        .str.contains(
            r"cephalosporins|resistance$|antibiotic group",
            case=False,
            regex=True,
            na=False,
        )
    )

    valid &= ~group_like

    work = work.loc[valid].copy()

    print("Source aggregate records:", len(aggregate))
    print("Structurally screened records:", len(work))
    print(
        "Excluded records:",
        len(aggregate) - len(work)
    )

    print("\n===== EXPANDED FORECAST EVALUATION =====")

    predictions = []
    detailed_results = []
    excluded_groups = []

    for metadata, frame in work.groupby(
        keys,
        dropna=False,
    ):

        metadata = {
            column: (
                None if pd.isna(value)
                else str(value)
            )
            for column, value in zip(keys, metadata)
        }

        frame = frame.sort_values("_year")

        years = frame["_year"].to_numpy(
            dtype=int
        )

        values = frame["_value"].to_numpy(
            dtype=float
        )

        if (
            len(years) < 5
            or len(set(years)) != len(years)
            or not np.all(np.diff(years) == 1)
        ):

            excluded_groups.append({
                "metadata": metadata,
                "reason": (
                    "Insufficient consecutive history "
                    "or duplicate annual observations."
                ),
            })

            continue

        # Evaluate a common 2024 holdout.
        # Keep the earlier 2023 experiment separate.

        if years[-1] != 2024:

            excluded_groups.append({
                "metadata": metadata,
                "reason": "Not part of the 2024 holdout cohort.",
            })

            continue

        result = evaluate_annual_series(
            years,
            values,
        )

        # Fixed persistence benchmark.
        # Selected models use training-period errors only.

        row = {
            **metadata,
            "training_observations": len(years) - 1,
            "test_year": result["test_year"],
            "actual": result["actual"],
            "selected_model": result["selected_model"],
            "selected_prediction": (
                result["selected_prediction"]
            ),
        }

        row.update(
            result["model_predictions"]
        )

        row["absolute_error_pp"] = abs(
            row["actual"]
            - row["selected_prediction"]
        )

        predictions.append(row)

        detailed_results.append({
            "metadata": metadata,
            **result,
        })

        print(
            metadata["organism"],
            "|", metadata["antibiotic"],
            "|", metadata["specimen_type"],
            "| Actual:", round(row["actual"], 4),
            "| Predicted:",
            round(row["selected_prediction"], 4),
            "| Error:",
            round(row["absolute_error_pp"], 4),
        )

    if not predictions:
        raise RuntimeError(
            "No eligible 2024 short-history groups."
        )

    frame = pd.DataFrame(predictions)

    actual = frame["actual"].to_numpy()

    comparison = {}

    for model in MODELS:

        comparison[model] = performance_metrics(
            actual,
            frame[model],
        )

    comparison["Training-selected model"] = (
        performance_metrics(
            actual,
            frame["selected_prediction"],
        )
    )

    selected_metrics = comparison[
        "Training-selected model"
    ]

    baseline = comparison["Persistence"]

    relative_improvement = None

    if baseline["mae_pp"] > 0:

        relative_improvement = (
            1 - selected_metrics["mae_pp"]
            / baseline["mae_pp"]
        ) * 100

    print("\n===== REAL WORLD MODEL COMPARISON =====")

    for model, result in comparison.items():

        print("\nMODEL:", model)

        for key, value in result.items():

            if isinstance(value, float):
                value = round(value, 6)

            print(key, ":", value)

    print(
        "\nRelative improvement over persistence:",
        relative_improvement,
    )

    print(
        "Retrospective lowest-MAE model:",
        min(
            comparison,
            key=lambda model:
                comparison[model]["mae_pp"]
        ),
    )

    print(
        "The retrospective winner is not "
        "independently validated."
    )

    print("\n===== ORGANISM-WISE PERFORMANCE =====")

    organism_results = []

    for organism, subset in frame.groupby(
        "organism"
    ):

        result = performance_metrics(
            subset["actual"],
            subset["selected_prediction"],
        )

        organism_results.append({
            "organism": str(organism),
            **result,
        })

        print(
            organism,
            "| Observations:", result["observations"],
            "| MAE:", round(result["mae_pp"], 4),
            "| RMSE:", round(result["rmse_pp"], 4),
        )

    print("\n===== EVIDENCE-SPECIFIC ANALYTICS =====")

    evidence = {
        "who_glass_aggregate": (
            aggregate_resistance(aggregate)
        ),
        "who_glass_group_indicators": (
            reported_indicator_inventory(
                groups,
                ["reported_resistance_percentage"],
            )
        ),
        "who_glass_time_series": {
            "records": len(time_series),
            "forecast_evaluation": "EXCLUDED",
            "reason": (
                "Overlapping records and unresolved "
                "target comparability."
            ),
        },
        "bvbrc_sir": ast_distribution(sir),
        "bvbrc_mic": measurement_inventory(
            mic, "mg/L"
        ),
        "bvbrc_zone": measurement_inventory(
            zone, "mm"
        ),
        "icmr": reported_indicator_inventory(
            icmr,
            [
                "susceptibility_percentage",
                "intermediate_percentage",
                "resistance_percentage",
            ],
        ),
        "ncdc": reported_indicator_inventory(
            ncdc,
            ["reported_resistance_percentage"],
        ),
    }

    print(json.dumps(
        evidence,
        indent=2,
        allow_nan=False,
    ))

    print("\n===== PERFORMANCE REPORT GENERATION =====")

    frame.to_csv(
        REPORTS / "day7_real_predictions.csv",
        index=False,
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=frame["actual"],
        y=frame["selected_prediction"],
        mode="markers",
        text=(
            frame["organism"]
            + " | "
            + frame["antibiotic"]
            + " | "
            + frame["specimen_type"]
        ),
        name="Actual vs predicted",
    ))

    fig.add_trace(go.Scatter(
        x=[0, 100],
        y=[0, 100],
        mode="lines",
        name="Perfect agreement",
    ))

    fig.update_layout(
        title="Real-world 2024 resistance holdout",
        xaxis_title="Actual resistance (%)",
        yaxis_title="Predicted resistance (%)",
        template="plotly_white",
    )

    fig.write_html(
        str(
            REPORTS /
            "day7_actual_vs_predicted.html"
        ),
        include_plotlyjs=True,
    )

    fig = go.Figure()

    for metric in ("mae_pp", "rmse_pp"):

        fig.add_trace(go.Bar(
            x=list(comparison),
            y=[
                result[metric]
                for result in comparison.values()
            ],
            name=metric.upper(),
        ))

    fig.update_layout(
        title="Real-world forecasting model comparison",
        barmode="group",
        yaxis_title="Error (percentage points)",
        template="plotly_white",
    )

    fig.write_html(
        str(
            REPORTS /
            "day7_model_comparison.html"
        ),
        include_plotlyjs=True,
    )

    report = {
        "project": "PURVARAKSHA AGENT",
        "member": "Member 3",
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "synthetic": False,
        "research_inventory_records": total_records,
        "dataset_inventory": inventory,
        "source_authorization_verified": False,
        "scientific_validation_completed": False,
        "production_approved": False,
        "expanded_forecasting": {
            "source": "WHO GLASS",
            "frequency": "Annual",
            "holdout_year": 2024,
            "minimum_history": 5,
            "minimum_tested_count": 30,
            "evaluated_groups": len(predictions),
            "holdout_observations": len(predictions),
            "selected_model_metrics": selected_metrics,
            "model_comparison": comparison,
            "relative_mae_improvement_percent": (
                relative_improvement
            ),
            "organism_results": organism_results,
            "group_results": detailed_results,
            "excluded_groups": excluded_groups,
        },
        "previous_day6_forecasting": (
            previous["forecasting"]
        ),
        "evidence_specific_analytics": evidence,
        "risk_classification_accuracy": None,
        "anomaly_detection_accuracy": None,
        "early_warning_accuracy": None,
        "live_agent_accuracy": None,
        "limitations": [
            "All results are exploratory research results.",
            "Five-year series are a separate short-history experiment.",
            "The existing seven-period production-code threshold is unchanged.",
            "Short series may have only one model-selection validation observation.",
            "Different antibiotic groups may share surveillance populations.",
            "Holdout observations are not necessarily statistically independent.",
            "2024 observations were available in earlier dataset audits.",
            "This is retrospective testing, not prospective validation.",
            "Scientific comparability requires independent review.",
            "The lowest test-error model cannot be claimed as independently validated.",
            "No synthetic observations were used for real-data evaluation.",
            "No monthly observations were manufactured.",
            "No missing AST counts were invented.",
            "No patient-level prediction was performed.",
            "Risk and anomaly reference labels remain unavailable.",
            "The research interface is not registered with the live agent.",
        ],
    }

    path = REPORTS / "day7_final_evaluation.json"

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
        "## Day 7 Expanded Real-World Evaluation",
        "",
        "Status: Exploratory research evaluation",
        "",
        f"Research inventory: {total_records}",
        f"2024 holdout observations: {len(predictions)}",
        "Synthetic evaluation observations: 0",
        "",
        "## Model Comparison",
        "",
        "| Model | MAE (pp) | RMSE (pp) | MAPE (%) |",
        "|---|---:|---:|---:|",
    ]

    for model, result in comparison.items():

        mape = result["mape_percent"]

        mape_text = (
            "N/A" if mape is None
            else f"{mape:.4f}"
        )

        lines.append(
            f"| {model} | "
            f"{result['mae_pp']:.4f} | "
            f"{result['rmse_pp']:.4f} | "
            f"{mape_text} |"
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
        REPORTS /
        "day7_real_world_performance.md"
    ).write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print("\n========================================")
    print("EXPANDED REAL WORLD EVALUATION RESULTS")
    print("========================================")

    print("Research records:", total_records)
    print("2024 holdout observations:", len(predictions))
    print("Synthetic evaluation records: 0")

    for key, value in selected_metrics.items():
        print(key, ":", value)

    print("Report:", path)
    print("Scientific validation: NOT ESTABLISHED")
    print("Live agent accuracy: NOT ESTABLISHED")


if __name__ == "__main__":
    main()
