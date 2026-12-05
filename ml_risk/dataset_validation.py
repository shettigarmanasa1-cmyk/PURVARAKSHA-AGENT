"""Validate standardized AMR surveillance JSON datasets."""

import json

from pathlib import Path
from collections import Counter

from agent.data_contract import AMRDataset


def load_dataset(path):
    payload = json.loads(
        Path(path).read_text(
            encoding="utf-8-sig"
        )
    )

    return AMRDataset.model_validate(payload)


def audit_dataset(dataset):
    records = dataset.records

    standards = Counter(
        record.ast_standard
        for record in records
    )

    return {
        "dataset_id": dataset.dataset_id,
        "name": dataset.name,
        "source": dataset.source,
        "source_url": dataset.source_url,
        "synthetic": dataset.is_synthetic,
        "record_count": len(records),
        "bacteria_count": len({
            record.bacteria.casefold()
            for record in records
        }),
        "antibiotic_count": len({
            record.antibiotic.casefold()
            for record in records
        }),
        "location_count": len({
            record.location.casefold()
            for record in records
        }),
        "period_count": len({
            record.period
            for record in records
        }),
        "earliest_period": min(
            record.period for record in records
        ).isoformat(),
        "latest_period": max(
            record.period for record in records
        ).isoformat(),
        "ast_standards": dict(standards),
        "small_sample_records": sum(
            record.tested_count < 30
            for record in records
        ),
        "structural_validation": "passed",
        "source_authenticity_verified": False,
        "clinical_validation": False,
        "limitations": [
            "Structural validation does not verify provenance.",
            "Missing S/I/R counts must not be invented.",
            "AST breakpoint versions require separate review.",
            "Specimen and sampling comparability require review.",
        ],
    }
