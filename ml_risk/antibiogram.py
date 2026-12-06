"""Descriptive aggregate antibiogram analysis."""

from agent.data_contract import AMRDataset
from ml_risk.resistance import resistance_rows
from ml_risk.config import MAX_RESULT_ROWS


def calculate_antibiogram(
    dataset: AMRDataset,
    question: str = "",
) -> dict:

    results = resistance_rows(dataset)

    return {
        "method": "Descriptive S/I/R percentage analysis",
        "result_count": len(results),
        "returned_count": min(len(results), MAX_RESULT_ROWS),
        "truncated": len(results) > MAX_RESULT_ROWS,
        "results": results[:MAX_RESULT_ROWS],
        "limitations": [
            "Aggregate surveillance antibiogram.",
            "Small samples require cautious interpretation.",
            "Isolate deduplication cannot be verified.",
            "AST breakpoint compatibility requires review.",
            "Natural-language question filtering is not implemented.",
            "Not a clinical antibiotic recommendation.",
        ],
    }
