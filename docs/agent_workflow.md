# PURVARAKSHA AGENT - Investigation Workflow

## Task 2

Member 2 - AI Agent Development

## Workflow

1. Receive and validate a user question.
2. Identify analytical intents.
3. Create an ordered investigation plan.
4. Check whether a dataset is available.
5. Execute registered analytical tools.
6. Collect structured evidence.
7. Return findings and limitations.

## Execution Controls

- Maximum tool calls.
- Maximum workflow iterations.
- Time checks between tool calls.
- Stop dependent analysis when a tool fails.
- Reject empty or invalid evidence.
- Do not assign risk without analytical results.

## Demonstration Mode

The mock registry contains synthetic AMR results.

It accepts only the dataset ID demo_dataset.

Mock results are explicitly identified and must never
be interpreted as real surveillance findings.

The default registry does not produce synthetic
statistics automatically.

## Current Limitations

Intent identification is rule-based.

Questions are passed to analytical tools, but organism
and antibiotic filtering is not implemented yet.

The timeout is checked between calls and cannot
interrupt an already-running tool.

The LLM, dynamic tool calling and actual analytical
modules will be connected in subsequent tasks.

Risk classifications in demonstration mode are
synthetic and not clinically validated.

## Integration

The agent accepts a dataset ID and a question.

Future analytical adapters must validate dataset
access and return structured ToolResult objects.
