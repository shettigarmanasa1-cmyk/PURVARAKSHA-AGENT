# PURVARAKSHA AGENT - Analytical Integration

## Task 6

Member 2 - AI Agent Development

## Purpose

Connect the AI agent to analytical functions
through validated datasets and structured evidence.

## Analytical Tools

- calculate_resistance
- analyze_trends
- detect_anomalies
- forecast_resistance
- assess_risk
- get_early_warnings

## Reference Calculations

Resistance percentage:

resistant_count / tested_count * 100

Trend comparison:

latest resistance percentage minus first
resistance percentage, in percentage points.

These are descriptive reference calculations
for integration testing.

They do not replace Member 3's final algorithms.

## Member 3 Handler Contract

Each handler accepts:

- dataset: AMRDataset
- question: str

Each handler returns a JSON-compatible dictionary.

Example:

def anomaly_handler(dataset, question):
    return member3_anomaly_function(dataset.records)

Register the handler using:

handlers = {
    "detect_anomalies": anomaly_handler,
}

registry = build_analytics_registry(
    repository,
    handlers,
)

## Risk Contract

Risk results must include:

- risk_level
- method
- reasons

Allowed risk levels:

Low, Medium, High, Critical, Unassessed.

Non-Unassessed risk levels require supporting
reasons and a method.

This validates the response structure, not the
scientific correctness of a risk classification.

## Safety

- Selected dataset restriction.
- Validated dataset retrieval.
- Registered analytical handlers only.
- JSON-compatible evidence validation.
- Evidence size limits.
- Synthetic-data provenance.
- No fabricated results for unavailable tools.
- No clinical diagnosis or prescription.

## Limitations

Reference calculations return all available
groups rather than filtering natural-language
questions into specific analytical parameters.

AST standards are separated, but breakpoint
versions and sampling comparability need review.

Trend comparison is descriptive and does not
establish statistical significance.

Member 3's actual anomaly detection, forecasting,
risk assessment and early-warning functions
remain to be connected.

The handler contract requires team agreement.

## Testing

python -m pytest tests/test_analytics_integration.py -v

python -m agent.analytics_check
