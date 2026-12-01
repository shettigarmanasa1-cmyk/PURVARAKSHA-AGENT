# PURVARAKSHA AGENT - Member 3 Day 2

## Role

Machine Learning and Risk Analysis

## Completed Modules

- Historical-baseline anomaly screening
- Scikit-learn linear regression forecasting
- Chronological expanding-window validation
- MAE and RMSE evaluation
- Persistence baseline comparison
- Provisional surveillance risk classification
- Evidence-based explanations
- High and Critical surveillance alerts
- Six analytics handler functions
- Extended synthetic demonstration
- Automated testing

## Anomaly Detection

The latest resistance percentage is compared with
earlier observations from the same analytical group.

A flag requires both a minimum increase of 10
percentage points and a standardized deviation of 3.

At least four historical observations are required.

These thresholds are provisional project heuristics.

## Forecasting

Linear regression uses elapsed calendar time.

At least six comparable observations are required.

Expanding-window validation compares predictions
against actual observations in chronological order.

MAE and RMSE are measured in percentage points.

A persistence baseline predicts the last observed value.

Linear regression is selected only when its historical
validation MAE is lower than the baseline MAE.

These scores are model-selection estimates, not
independent external test results.

## Provisional Surveillance Risk Bands

| Observed resistance | Base priority |
|---|---|
| Below 25 percent | Low |
| 25 to below 50 percent | Medium |
| 50 to below 75 percent | High |
| 75 percent and above | Critical |

Low and Medium priorities may be raised by one level
when a substantial recent increase or anomaly is found.

Small samples and unknown AST standards are Unassessed.

These categories are not validated clinical thresholds.

## Early Warning

High and Critical groups generate surveillance review
alerts with observed counts, percentages, uncertainty,
reasons, explanations and synthetic-data provenance.

## Agent Integration Contract

Import:

    from ml_risk.handlers import build_ml_handlers

The function returns handlers for:

- calculate_resistance
- analyze_trends
- detect_anomalies
- forecast_resistance
- assess_risk
- get_early_warnings

Each handler accepts dataset and question arguments
and returns a JSON-compatible dictionary.

Registration into the running agent is pending.

## Limitations

- Current automated evaluation uses synthetic data.
- Real-world forecasting accuracy is not established.
- Surveillance thresholds require expert validation.
- AST breakpoint versions and sampling comparability
  cannot be fully verified from the current contract.
- Anomaly screening does not adjust for seasonality.
- Forecast prediction intervals are not implemented.
- Natural-language filtering is pending.
- Large response payload handling requires integration tests.
- No clinical diagnosis or treatment recommendations.

## Day 3 Tasks

- Register analytics handlers in the AI agent
- Test actual agent tool execution
- Verify Member 1 dataset compatibility
- Validate real surveillance data
- Coordinate outputs with Member 4 frontend
- Perform integration and edge-case testing
