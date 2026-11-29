# PURVARAKSHA AGENT API

Member 2 - AI Agent Development

## Start the local backend

Activate the virtual environment.

Enable synthetic demonstration mode:

$env:PURVARAKSHA_DEMO_MODE = "1"

Start the backend:

python -m uvicorn backend.agent_api:app --host 127.0.0.1 --port 8000

API documentation:

http://127.0.0.1:8000/docs

## Endpoints

GET /
Application information.

GET /health
Backend health and provider configuration.

GET /api/agent/capabilities
Available agent capabilities and connected tools.

GET /api/agent/datasets
List available datasets.

GET /api/agent/datasets/{dataset_id}
Retrieve dataset metadata.

POST /api/agent/chat
Submit a natural-language question.

## Chat Request

{
    "question": "Show resistance trends.",
    "dataset_id": "integration_demo"
}

The dataset ID is optional for educational questions.

## Chat Response

The response contains:

- status
- answer
- dataset_id
- risk_level
- evidence
- tools_used
- limitations
- is_mock
- disclaimer

Possible response statuses:

- completed
- needs_data
- not_ready
- error

Invalid request schemas return HTTP 422.

An unknown dataset summary returns HTTP 404.

## React Integration

Example:

const response = await fetch(
    "http://127.0.0.1:8000/api/agent/chat",
    {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            question: "Show resistance trends.",
            dataset_id: "integration_demo"
        })
    }
);

const result = await response.json();

Display result.answer, result.evidence,
result.risk_level and result.limitations.

Always display synthetic-data and surveillance
disclaimers where applicable.

Treat returned text as untrusted content.
Do not render unsanitized HTML.

## Team Integration

Member 1 supplies a populated DatasetRepository.

Member 3 supplies registered analytical handlers.

Member 4 integrates the API with the React frontend.

Use create_app(repository, handlers, llm_service)
to inject the team components.

Do not create a separate competing backend server
when merging into the final application.

## Security and Limitations

This is a local development API.

Authentication, authorization, persistent storage,
rate limiting and production deployment security
are not implemented.

Demo mode is disabled by default.

Evidence validation checks structure and selected
numerical relationships, not scientific validity.

Intent-based completeness checks are heuristic.

Reference analytics do not replace Member 3's models.

Only aggregated public or synthetic data should be
used with this prototype and its external AI provider.

Do not submit personal medical records.
