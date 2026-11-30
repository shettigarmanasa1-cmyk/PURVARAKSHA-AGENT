# PURVARAKSHA AGENT - LLM Integration

## Task 3

Member 2 - AI Agent Development

## Provider

Google Gemini API.

The service uses Gemini's OpenAI-compatible endpoint.

Initial model: gemini-3.5-flash-lite.

## Configuration

Create a local .env file containing:

- GEMINI_API_KEY
- GEMINI_MODEL
- GEMINI_TIMEOUT

Never commit API keys to GitHub.

## Components

- llm_config.py: Environment configuration.
- llm_service.py: Gemini API communication.
- llm_check.py: Real connection testing.

## Features

- Natural-language text generation.
- Structured tool-call response handling.
- Configurable model and timeout.
- Authentication error handling.
- Rate-limit error handling.
- Network and timeout error handling.
- Mock API unit tests.

## Testing

python -m pytest tests/test_llm_service.py -v

python -m agent.llm_check

## Data Privacy

Only public, aggregated or synthetic AMR data should
be submitted to the free-tier AI service.

Never send identifiable patient records or credentials.

## Limitations

Dynamic tool execution will be implemented in Task 4.

Provider availability and free-tier quotas may change.
