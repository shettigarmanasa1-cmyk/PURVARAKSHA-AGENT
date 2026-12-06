"""AMR resistance and susceptibility calculations."""

from math import sqrt

from agent.data_contract import AMRDataset
from ml_risk.config import (
    MIN_SAMPLE_SIZE,
    CONFIDENCE_Z,
    MAX_RESULT_ROWS,
)


def percentage(count, total):
    if total <= 0:
        raise ValueError("Tested count must be positive.")
    return round(count / total * 100, 4)


def wilson_interval(count, total):
    if total <= 0 or not 0 <= count <= total:
        raise ValueError("Invalid surveillance counts.")

    p = count / total
    z = CONFIDENCE_Z
    denominator = 1 + z ** 2 / total

    center = (
        p + z ** 2 / (2 * total)
    ) / denominator

    margin = (
        z * sqrt(
            p * (1 - p) / total
            + z ** 2 / (4 * total ** 2)
        )
    ) / denominator

    return {
        "lower": round(max(0, center - margin) * 100, 4),
        "upper": round(min(1, center + margin) * 100, 4),
    }


def resistance_rows(dataset: AMRDataset):
    results = []

    for record in dataset.records:
        n = record.tested_count

        results.append({
            "period": record.period.isoformat(),
            "bacteria": record.bacteria,
            "antibiotic": record.antibiotic,
            "location": record.location,
            "ast_standard": record.ast_standard,
            "tested_count": n,
            "resistant_count": record.resistant_count,
            "intermediate_count": record.intermediate_count,
            "susceptible_count": record.susceptible_count,
            "resistance_percentage": percentage(
                record.resistant_count, n
            ),
            "intermediate_percentage": percentage(
                record.intermediate_count, n
            ),
            "susceptibility_percentage": percentage(
                record.susceptible_count, n
            ),
            "resistance_ci_95": wilson_interval(
                record.resistant_count, n
            ),
            "sample_size_status": (
                "adequate_by_demo_threshold"
                if n >= MIN_SAMPLE_SIZE
                else "small_sample"
            ),
        })

    return sorted(
        results,
        key=lambda row: (
            row["period"],
            row["bacteria"].casefold(),
            row["antibiotic"].casefold(),
            row["location"].casefold(),
            row["ast_standard"],
        ),
    )


def calculate_resistance(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    results = resistance_rows(dataset)

    return {
        "method": "resistant_count / tested_count * 100",
        "confidence_interval_method": "95% Wilson interval",
        "result_count": len(results),
        "returned_count": min(len(results), MAX_RESULT_ROWS),
        "truncated": len(results) > MAX_RESULT_ROWS,
        "results": results[:MAX_RESULT_ROWS],
        "limitations": [
            "Descriptive surveillance results only.",
            "Intermediate outcomes are not resistant.",
            "Groups are separated by period, location and AST standard.",
            "Sample threshold is a provisional screening rule.",
            "Confidence intervals assume independent observations.",
            "Natural-language question filtering is not implemented.",
            "Results are not for clinical treatment decisions.",
        ],
    }
