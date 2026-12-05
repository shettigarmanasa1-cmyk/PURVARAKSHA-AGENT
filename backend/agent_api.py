"""PURVARAKSHA AGENT local prototype API."""

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agent.analytics_adapter import build_analytics_registry
from agent.chat_service import ChatService
from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.data_demo import build_demo_repository
from agent.data_repository import DatasetRepository
from agent.final_service import FinalAgentService
from agent.fallback_service import FallbackService
from agent.llm_service import LLMService
from agent.member1_adapter import Member1Adapter
from agent.reference_analytics import build_reference_handlers
from agent.schemas import AgentRequest, AgentResponse


def create_app(
    repository=None,
    handlers=None,
    llm_service=None,
):

    if repository is None:

        demo_enabled = (
            os.getenv(
                "PURVARAKSHA_DEMO_MODE", "0"
            ) == "1"
        )

        repository = (
            build_demo_repository()
            if demo_enabled
            else DatasetRepository()
        )

    if handlers is None:

        handlers = build_reference_handlers()

    if llm_service is None:

        llm_service = LLMService()

    registry = build_analytics_registry(
        repository,
        handlers,
    )

    agent = PurvarakshaAgent(
        config=AgentConfig(
            max_iterations=8,
            max_tool_calls=8,
            timeout_seconds=120,
        ),
        registry=registry,
        llm_service=llm_service,
    )

    chat = ChatService(
        agent=agent,
        llm_service=llm_service,
    )

    primary_service = FinalAgentService(chat)

    fallback_agent = PurvarakshaAgent(
        config=AgentConfig(
            max_iterations=8,
            max_tool_calls=8,
            timeout_seconds=120,
        ),
        registry=registry,
    )

    fallback_chat = ChatService(
        agent=fallback_agent,
        llm_service=llm_service,
    )

    fallback_service = FinalAgentService(
        fallback_chat
    )

    final_service = FallbackService(
        primary_service=primary_service,
        fallback_service=fallback_service,
        cooldown_seconds=300,
    )

    app = FastAPI(
        title="PURVARAKSHA AGENT API",
        version="1.0.0",
        description=(
            "AMR surveillance and early-warning "
            "prototype AI agent."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    app.state.repository = repository
    app.state.agent = agent
    app.state.final_service = final_service

    @app.get("/")
    def root():

        return {
            "application": "PURVARAKSHA AGENT",
            "version": "1.0.0",
            "scope": "Public-health AMR surveillance",
            "prototype": True,
        }

    @app.get("/health")
    def health():

        return {
            "status": "healthy",
            "provider": "gemini",
            "llm_configured": llm_service.is_configured,
            **final_service.get_status(),
            "dataset_count": len(
                repository.list_datasets()
            ),
        }

    @app.get("/api/agent/capabilities")
    def capabilities():

        result = agent.get_capabilities()

        result["connected_analytical_tools"] = sorted(
            handlers.keys()
        )

        result["connected_data_discovery_tools"] = sorted(
            tool["name"]
            for tool in Member1Adapter().list_tools()
        )

        result["data_discovery_read_only"] = True
        result["data_discovery_requires_dataset"] = False

        result["prototype"] = True

        return result

    @app.get("/api/agent/datasets")
    def datasets():

        return {
            "datasets": repository.list_datasets(),
        }

    @app.get("/api/agent/datasets/{dataset_id}")
    def dataset_summary(dataset_id: str):

        result = registry.execute(
            "get_dataset_summary",
            dataset_id=dataset_id,
        )

        if not result.success:

            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )

        return result

    @app.post(
        "/api/agent/chat",
        response_model=AgentResponse,
    )
    def chat_endpoint(request: AgentRequest):

        return final_service.answer(request)

    return app


app = create_app()
