# Automatic AI Fallback

## Primary Mode

Gemini performs natural-language reasoning
and dynamic analytical tool selection.

## Fallback Mode

If Gemini encounters a recognized provider
failure, the agent uses its existing
rule-based investigation workflow.

The same analytical tools, dataset repository,
evidence validator and response builder are used.

Fallback mode is explicitly identified
in the answer and limitations.

## Supported Provider Failures

- Rate limits.
- Connection failures.
- Timeouts.
- Authentication failures.
- Selected server-side errors.

Analytical validation errors are not hidden
by automatic fallback.

## Cooldown

After a recognized provider failure,
dataset investigations use fallback mode
for five minutes before Gemini is attempted again.

This cooldown does not reset Google's quota.

The cooldown is maintained in memory and
is reset when the backend restarts.

## Limitations

Fallback supports recognized dataset
investigation intents.

General educational AI questions remain
unavailable when Gemini is unavailable.

Unconnected analytical modules remain
unavailable in both modes.

Fallback does not generate invented
forecasts, anomalies or risk classifications.

No automatic retry loop is used, avoiding
additional consumption of exhausted quotas.

## Testing

Run:

python -m agent.fallback_check

This test simulates a Gemini rate-limit
failure without making external API requests.

The live Gemini integration must still be
verified separately after the quota resets.
