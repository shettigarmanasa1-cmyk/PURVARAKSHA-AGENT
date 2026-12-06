# Member 3 - Research Analytics Agent Handover

## Scope

The Member 3 research analytics adapter provides four
read-only local research evidence operations.

It does not modify Member 2 agent internals, Member 1
data engineering modules or Member 4 frontend code.

## Proposed Tool Names

1. get_research_evaluation_summary
2. get_research_model_comparison
3. get_research_error_analysis
4. get_research_limitations

## Python Interface

Import from ml_risk.research_agent_adapter:

- get_research_tool_definitions()
- execute_research_tool(tool_name, arguments)
- build_research_evidence_summary()

All proposed tools accept an empty arguments object.

The default report location is:

data/local/reports/day8_final_evaluation.json

The report path is trusted developer configuration,
not a public tool argument.

## Example

```python
from ml_risk.research_agent_adapter import (
    execute_research_tool,
)

result = execute_research_tool(
    "get_research_evaluation_summary",
    {},
)

if result["success"]:
    print(result["data"])
else:
    print(result["error"])
```

## Existing Analytical Tools

The original six Member 3 analytical handlers remain
unchanged:

- calculate_resistance
- analyze_trends
- detect_anomalies
- forecast_resistance
- assess_risk
- get_early_warnings

## Evidence and Safety Requirements

The research adapter rejects unsupported approval
claims, non-finite metrics, inconsistent observation
counts and unsupported predictive accuracy claims.

It distinguishes historical forecasting agreement
from overall platform accuracy.

No clinical diagnosis or treatment recommendation
is provided by this adapter.

## Integration Instructions for Member 2

1. Review the proposed tool definitions.
2. Confirm compatibility with the current tool registry,
   planner, executor and response schema.
3. Confirm authorization for use of research reports.
4. Adapt the four proposed tools to the approved
   agent execution contract.
5. Preserve mandatory research limitations.
6. Test live LLM tool selection and evidence fidelity.
7. Coordinate shared changes before merging.

The proposed function definitions are not automatically
registered with the live AI agent.

The deterministic summary is not evidence of successful
live LLM execution.

## Local Report Availability

Research datasets and evaluation reports are excluded
from Git. A fresh clone does not contain these reports.

Authorized developers must obtain the required local
report through the approved team workflow.

Missing or invalid reports produce an unavailable
evidence response rather than invented results.

## Member 4 Handover

Overall platform integration, frontend display and
end-to-end platform testing remain Member 4 tasks.

## Validation Limitations

No new independent dataset was collected on Day 9.

Scientific review, source authorization and independent
external validation remain pending.

This work is exploratory and is not production approved.
