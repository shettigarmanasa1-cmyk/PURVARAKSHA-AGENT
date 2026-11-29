# PURVARAKSHA AGENT - Data Integration

## Task 5

Member 2 - AI Agent Development

## Purpose

Connect the AI agent to validated AMR surveillance
datasets supplied by the data engineering module.

## Proposed Dataset Contract

Dataset metadata:

- dataset_id
- name
- source
- source_url (optional)
- is_synthetic
- records

Each aggregated surveillance record contains:

- period: ISO date representing surveillance period
- bacteria
- antibiotic
- location
- tested_count
- resistant_count
- intermediate_count
- susceptible_count
- ast_standard

## Validation

- Required fields must be present.
- Counts must be non-negative integers.
- Tested count must be positive.
- S + I + R must equal tested count.
- Duplicate aggregate records are rejected.
- Unexpected fields are rejected.
- Synthetic data must be explicitly identified.

This contract assumes complete S/I/R counts.

Missing AST outcomes must not be treated as
susceptible or converted to zero without evidence.

## Member 1 Integration

Member 1 supplies a standardized dataset payload.

The agent accepts the payload using:

repository.ingest(payload)

The repository validates and stores the dataset.

## Member 2 Integration

registry = build_data_registry(repository)

Pass the registry and LLMService to PurvarakshaAgent.

The agent can retrieve dataset metadata using
get_dataset_summary.

## Member 3 Integration

Analytical adapters will retrieve validated records
from the repository using the selected dataset ID.

Analytical functions will replace pending handlers
during Task 6.

## Limitations

The data contract is proposed and requires team
agreement.

The repository currently uses in-memory storage.

Structural validation does not establish clinical
validity, source authenticity or completeness.

Different AST standards may not be comparable.

The demonstration uses synthetic records.

No actual Member 1 pipeline has been connected yet.

## Testing

python -m pytest tests/test_data_integration.py -v

python -m agent.data_check
