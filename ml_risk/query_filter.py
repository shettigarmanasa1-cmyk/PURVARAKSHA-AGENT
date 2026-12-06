"""Conservative dataset filtering for surveillance queries."""

import re

from agent.analytics_contract import AnalyticsUnavailableError
from agent.data_contract import AMRDataset


FIELDS = (
    "bacteria",
    "antibiotic",
    "location",
    "ast_standard",
)


def normalize(value):
    return " ".join(value.casefold().split())


def contains_term(question, term):
    return re.search(
        r"(?<!\w)" + re.escape(term) + r"(?!\w)",
        question,
    ) is not None


def filter_dataset(dataset, question=""):
    question = normalize(question or "")

    selected = {}
    records = list(dataset.records)

    for field in FIELDS:
        available = {
            normalize(getattr(record, field))
            for record in dataset.records
        }

        matches = {
            value
            for value in available
            if contains_term(question, value)
        }

        if field == "bacteria":
            for value in available:
                parts = value.split()

                if len(parts) == 2:
                    abbreviation = (
                        parts[0][0] + ". " + parts[1]
                    )

                    if contains_term(question, abbreviation):
                        matches.add(value)

        if matches:
            selected[field] = sorted(matches)

    explicit_filters = re.findall(
        r'(bacteria|antibiotic|location|ast_standard)'
        r'\s*=\s*"([^"]+)"',
        question,
    )

    for field, value in explicit_filters:
        value = normalize(value)

        available = {
            normalize(getattr(record, field))
            for record in dataset.records
        }

        if value not in available:
            raise AnalyticsUnavailableError(
                f"No matching {field} in dataset."
            )

        selected[field] = [value]

    for field, values in selected.items():
        records = [
            record
            for record in records
            if normalize(getattr(record, field)) in values
        ]

    if not records:
        raise AnalyticsUnavailableError(
            "No records match the requested filters."
        )

    filtered = AMRDataset.model_validate({
        **dataset.model_dump(),
        "records": records,
    })

    metadata = {
        "original_record_count": len(dataset.records),
        "matched_record_count": len(records),
        "applied_filters": selected,
        "scope": (
            "matched_dataset_subset"
            if selected
            else "entire_dataset"
        ),
        "method": "Known dataset label matching",
        "limitations": [
            "This is conservative label matching.",
            "Complex natural-language intent is not resolved.",
            "Unrecognized free-text terms may not filter data.",
            "Date ranges and negation are not interpreted.",
        ],
    }

    return filtered, metadata
