# PURVARAKSHA AGENT - AI Tool Calling

## Task 4

Member 2 - AI Agent Development

## Architecture

Gemini receives the user question and registered
tool definitions.

The model selects analytical tools dynamically.

The tool executor validates the tool name, dataset
ID, arguments and returned evidence.

The tool result is returned to Gemini for further
investigation.

## Available Tools

- get_dataset_summary
- calculate_resistance
- analyze_trends
- detect_anomalies
- forecast_resistance
- assess_risk
- get_early_warnings

## Safety Controls

- Registered tools only.
- Selected dataset restriction.
- JSON argument validation.
- Maximum tool-call count.
- Maximum investigation iterations.
- Elapsed time checks between calls.
- Duplicate tool-call ID rejection.
- Evidence validation.
- Tool result size limits.
- Explicit synthetic-data disclosure.

## Workflow Modes

Rule-based mode remains available for offline
development and existing regression tests.

Gemini-driven mode is enabled by supplying an
LLMService instance to PurvarakshaAgent.

## Testing

python -m pytest tests/test_agentic_workflow.py -v

python -m agent.tool_call_check

## Limitations

Analytical tools still use synthetic demonstration
data in the live tool-calling test.

Dataset selection is not a substitute for user
authentication and authorization.

Tool-specific analytical prerequisites will be
enforced by the actual analytical adapters.

The timeout checks cannot interrupt a running tool
or an active provider request.

AI-generated narrative claims are not yet validated.
The workflow currently returns a deterministic
summary with structured evidence.

Only public, aggregated or synthetic data should
be sent to the free-tier AI provider.
