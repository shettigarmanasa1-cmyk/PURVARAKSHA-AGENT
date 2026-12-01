"""Run all Member 3 analytics on synthetic data."""

import json

from agent.data_repository import DatasetRepository
from ml_risk.handlers import build_ml_handlers


def build_extended_demo():
    records = []

    for index, resistant in enumerate(
        [20, 21, 19, 20, 22, 23, 25, 60]
    ):
        records.append({
            "period": f"2026-{index + 1:02d}-01",
            "bacteria": "Escherichia coli",
            "antibiotic": "Ciprofloxacin",
            "location": "Synthetic Demo Region",
            "ast_standard": "CLSI",
            "tested_count": 100,
            "resistant_count": resistant,
            "intermediate_count": 5,
            "susceptible_count": 95 - resistant,
        })

    return DatasetRepository().ingest({
        "dataset_id": "member3_extended_demo",
        "name": "Extended synthetic AMR demonstration",
        "source": "Locally generated demonstration data",
        "is_synthetic": True,
        "records": records,
    })


def main():
    dataset = build_extended_demo()

    print("SYNTHETIC DEMONSTRATION ONLY")

    for name, handler in build_ml_handlers().items():
        print("\n" + "=" * 60)
        print(name.upper())
        print("=" * 60)

        result = handler(
            dataset=dataset,
            question="Analyze resistance surveillance data",
        )

        print(json.dumps(
            result,
            indent=2,
            allow_nan=False,
        ))


if __name__ == "__main__":
    main()
