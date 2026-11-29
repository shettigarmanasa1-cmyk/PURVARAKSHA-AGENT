# PURVARAKSHA AGENT - Natural Language Chat

## Task 7

Member 2 - AI Agent Development

## Purpose

Allow users to ask AMR questions using ordinary
English instead of manually selecting tools.

## Question Categories

- Greeting
- General AMR educational question
- Dataset-specific question
- Individual medical request
- Unclear or unsupported question

## General Questions

Gemini generates educational explanations.

No analytical evidence or dataset-specific
statistics are claimed.

## Dataset Questions

The agent investigates the selected dataset
through registered analytical tools.

A deterministic answer builder converts
structured evidence into readable English.

This prevents the answer generator from
inventing new analytical statistics.

## Frontend Integration

Create a ChatService using the configured
PurvarakshaAgent and LLMService.

Example:

chat = ChatService(agent, llm_service)

request = AgentRequest(
    question="Show resistance trends",
    dataset_id="integration_demo",
)

response = chat.answer(request)

The response includes:

- status
- answer
- dataset_id
- risk_level
- evidence
- tools_used
- limitations
- is_mock
- disclaimer

## Safety

Personal medical requests matching supported
patterns receive a scope limitation response.

Synthetic data is explicitly identified.

Missing datasets are handled without
fabricating results.

Risk is obtained from analytical evidence.

## Limitations

Question classification is rule-based and
does not cover every possible wording.

Educational AI responses are not independently
fact-checked.

The medical request patterns are not a complete
medical safety classifier.

Dataset answers currently display compatible
analytical results rather than performing
complete question-specific filtering.

Anomaly, forecast and early-warning outputs
require their final analytical schemas.

Conversation history is not yet supported.

Final evidence validation and backend API
integration will be addressed in Task 8.

## Testing

python -m pytest tests/test_chat_service.py -v

python -m agent.chat_check
