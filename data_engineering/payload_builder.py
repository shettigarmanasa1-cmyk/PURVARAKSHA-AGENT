"""Build validated synthetic AMR demonstration payloads."""

from hashlib import sha256
import json

import pandas as pd

from agent.data_contract import AMRDataset

from data_engineering.agent_compatibility import (
    validate_candidate_record,
    normalize_text,
)

from data_engineering.dataset_guard import (
    assess_dataset_guard,
)


class PayloadBuildError(ValueError):
    """Dataset cannot be represented safely."""


def generate_synthetic_demo():
    """Generate fictional AMR surveillance records locally."""

    records = []

    for period, tested, resistant, intermediate in [
        ("2023-01-01", 100, 30, 10),
        ("2023-02-01", 120, 40, 10),
        ("2023-03-01", 110, 35, 10),
        ("2023-04-01", 130, 50, 10),
        ("2023-05-01", 140, 55, 15),
        ("2023-06-01", 150, 60, 15),
    ]:
        records.append({
            "period": period,
            "organism": "Escherichia coli",
            "antibiotic": "Amikacin",
            "location": "Synthetic Demo Region",
            "number_tested": tested,
            "number_resistant": resistant,
            "number_intermediate": intermediate,
            "number_susceptible": (
                tested - resistant - intermediate
            ),
            "breakpoint_standard": "CLSI",
            "specimen": "Blood",
            "reporting_frequency": "monthly",
            "population_scope": (
                "Synthetic surveillance population"
            ),
        })

    metadata = {
        "is_synthetic": True,
        "aggregation_level": "aggregate",
        "counts_are_exact": True,
        "period_semantics": "month_start",
        "non_overlapping_populations": True,
    }

    return pd.DataFrame(records), metadata


def build_synthetic_demo_payload(
    *,
    dataset_id="member1_synthetic_demo",
):
    """Build a payload only from internally generated demo data.

    Arbitrary uploaded or real-world datasets are not accepted
    by this function.
    """

    data, metadata = generate_synthetic_demo()

    original = data.copy(deep=True)

    guard = assess_dataset_guard(
        data,
        metadata=metadata,
    )

    if not guard["synthetic_payload_candidate"]:
        raise PayloadBuildError(
            "Dataset safeguards failed: "
            + ", ".join(guard["blocking_reasons"])
        )

    records = [
        validate_candidate_record(row).model_dump(
            mode="json"
        )
        for row in data.to_dict(orient="records")
    ]

    payload = {
        "dataset_id": normalize_text(dataset_id),
        "name": "Member 1 Synthetic AMR Demonstration",
        "source": "Locally generated fictional demonstration data",
        "source_url": None,
        "is_synthetic": True,
        "records": records,
    }

    validated = AMRDataset.model_validate(payload)

    payload = validated.model_dump(mode="json")

    canonical_payload = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )

    payload_hash = sha256(
        canonical_payload.encode("utf-8")
    ).hexdigest()

    pd.testing.assert_frame_equal(original, data)

    return {
        "payload_status": "SYNTHETIC_PAYLOAD_VALIDATED",
        "payload": payload,
        "manifest": {
            "dataset_id": validated.dataset_id,
            "record_count": len(validated.records),
            "payload_sha256": payload_hash,
            "is_synthetic": True,
            "data_origin": "internally_generated_demo",
            "dataset_context": guard["dataset_context"],
            "period_semantics": metadata["period_semantics"],
            "aggregation_level": metadata["aggregation_level"],
            "counts_are_exact": metadata["counts_are_exact"],
            "non_overlapping_populations": (
                metadata["non_overlapping_populations"]
            ),
            "scientific_validation_status": "NOT_ESTABLISHED",
            "authorization_status": "NOT_EVALUATED",
            "structural_contract_validated": True,
            "original_data_preserved": True,
            "analytics_approved": False,
            "production_approved": False,
            "repository_ingestion_approved": False,
            "individual_patient_prediction_eligible": False,
            "limitations": [
                "Fictional demonstration records only.",
                "Not evidence of real antimicrobial resistance.",
                "Specimen and population context are retained separately.",
                "Not suitable for clinical or patient-level decisions.",
            ],
        },
    }