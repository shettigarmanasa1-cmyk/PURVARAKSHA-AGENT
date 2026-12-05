"""Audit a dataset and execute all integrated analytical tools."""

import argparse
import json

from pathlib import Path

from agent.data_repository import DatasetRepository

from ml_risk.dataset_validation import (
    load_dataset,
    audit_dataset,
)

from ml_risk.evaluation import evaluate_forecasts
from ml_risk.integration import build_integrated_registry
from ml_risk.handlers import build_ml_handlers
from ml_risk.demo import build_extended_demo


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--dataset")
    parser.add_argument("--output")
    parser.add_argument("--question", default="")

    args = parser.parse_args()

    dataset = (
        load_dataset(args.dataset)
        if args.dataset
        else build_extended_demo()
    )

    repository = DatasetRepository()

    repository.ingest(
        dataset.model_dump(mode="json")
    )

    registry = build_integrated_registry(repository)

    tools = {}

    for name in build_ml_handlers():
        result = registry.execute(
            name,
            dataset_id=dataset.dataset_id,
            question=args.question,
        )

        tools[name] = result.model_dump(mode="json")

    report = {
        "dataset_audit": audit_dataset(dataset),
        "forecast_evaluation": evaluate_forecasts(dataset),
        "analytical_tools": tools,
    }

    serialized = json.dumps(
        report,
        indent=2,
        allow_nan=False,
    )

    if args.output:
        Path(args.output).write_text(
            serialized,
            encoding="utf-8",
        )

    print("Dataset:", dataset.dataset_id)
    print("Synthetic:", dataset.is_synthetic)
    print("Records:", len(dataset.records))

    for name, result in tools.items():
        print(
            name,
            "PASS" if result["success"] else "FAILED",
        )

    evaluation = report["forecast_evaluation"]

    print(
        "Evaluated groups:",
        evaluation["evaluated_group_count"],
    )

    print(
        "Holdout MAE:",
        evaluation["holdout_mae_pp"],
    )

    print(
        "Holdout RMSE:",
        evaluation["holdout_rmse_pp"],
    )

    if not all(
        result["success"]
        for result in tools.values()
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
