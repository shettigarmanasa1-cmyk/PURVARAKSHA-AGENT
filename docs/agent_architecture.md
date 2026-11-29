# PURVARAKSHA AGENT - AI Architecture

## Member

Member 2 - AI Agent Development

## Objective

Develop an AI surveillance agent that investigates AMR
datasets using analytical tools and generates explainable
responses supported by evidence.

## Architecture

User Request
    -> Input Validation
    -> Agent Reasoning
    -> Tool Selection
    -> Analytical Modules
    -> Evidence Collection
    -> Structured Response

## Components

- config.py: Agent settings and execution limits.
- schemas.py: Validated request and response models.
- prompts.py: Agent responsibilities and safety rules.
- tool_registry.py: Analytical tool registration and execution.
- core.py: Main agent foundation.

## Planned Analytical Tools

1. get_dataset_summary
2. calculate_resistance
3. analyze_trends
4. detect_anomalies
5. forecast_resistance
6. assess_risk
7. get_early_warnings

## Integration Responsibilities

Member 1 provides validated datasets.

Member 3 provides resistance analytics, anomaly detection,
forecasting and risk assessment.

Member 2 connects analytical tools to the AI agent.

Member 4 integrates the agent with the web interface.

## Current Status

Task 1 provides the agent architecture only.

Analytical tools are placeholders and cannot produce
real AMR statistics.

LLM integration and autonomous reasoning are pending.

Tool names and data contracts must be agreed upon by
all team members before final integration.

## Limitations

The system is a public-health surveillance prototype.
It does not provide patient diagnosis or antibiotic
prescriptions.
