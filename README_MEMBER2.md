# PURVARAKSHA AGENT - Member 2 Integration

## Role

Member 2 - AI Agent Developer

## Implemented Features

- AI agent orchestration
- Gemini LLM integration
- Secure tool registration and execution
- Member 1 data discovery integration
- FastAPI backend integration
- Natural-language question routing
- Evidence relevance validation
- Discovery request guard
- Synthetic data provenance labeling
- Provider failure handling and cooldown
- Medical request routing
- Adversarial tool-call validation

## Architecture

User Question
-> Question Router
-> Discovery Request Guard
-> Gemini Tool Selection
-> Evidence Relevance Validator
-> Secure Tool Executor
-> Member 1 Data Service
-> Evidence-Based Response

## Connected Data Discovery Tools

1. get_data_service_status
2. list_amr_data_sources
3. get_amr_data_source
4. get_synthetic_data_quality
5. get_synthetic_data_provenance
6. get_synthetic_dataset_summary

## Verification Results

- Automated tests: 1759 passed
- Failed tests: 0
- Live Gemini discovery tests: 6/6 passed
- Python compilation: successful
- Dependency compatibility: successful
- Git whitespace validation: successful

## Safety Controls

- Read-only data discovery
- Registered tool allowlist
- Source ID validation
- JSON argument validation
- Duplicate tool-call rejection
- Evidence relevance verification
- Unsupported discovery request rejection
- Synthetic data labeling
- No individual medical recommendations
- No unauthorized data ingestion or analytics

## Known Limitations

- Discovery supports controlled question formats.
- Synthetic data is not real surveillance evidence.
- Request guards are not universal prompt injection defenses.
- Real surveillance ingestion has not been approved.
- Actual Member 3 ML integration is pending.
- Latest live verification covered the discovery service.
- One non-blocking OpenTelemetry deprecation warning remains.

## Running Tests

python -m pytest -q

python -m compileall -q agent backend data_engineering tests

python -m pip check

## Configuration

Configure Gemini credentials in the local .env file.
Never commit API keys or other secrets.

## Integration Status

Member 1 data discovery: Implemented and tested.
Member 2 AI agent: Implemented and tested.
Member 3 ML integration: Pending.
Final repository submission: Pending.
