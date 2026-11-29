"""Main PURVARAKSHA agent architecture."""

import json

from agent.config import AgentConfig
from agent.prompts import SYSTEM_PROMPT
from agent.schemas import AgentRequest, AgentResponse
from agent.planner import create_plan
from agent.workflow import InvestigationWorkflow
from agent.agentic_workflow import AgenticWorkflow
from agent.llm_service import LLMService
from agent.tool_registry import (
    ToolRegistry,
    build_default_registry,
)


class PurvarakshaAgent:

    def __init__(
        self,
        config: AgentConfig | None = None,
        registry: ToolRegistry | None = None,
        llm_service: LLMService | None = None,
    ):

        self.config = config or AgentConfig()

        self.registry = (
            registry
            if registry is not None
            else build_default_registry()
        )

        self.system_prompt = SYSTEM_PROMPT
        self.llm_service = llm_service

        self.workflow = InvestigationWorkflow(
            registry=self.registry,
            config=self.config,
        )

        self.agentic_workflow = (
            AgenticWorkflow(
                registry=self.registry,
                llm_service=llm_service,
                config=self.config,
            )
            if llm_service is not None
            else None
        )

    def get_capabilities(self) -> dict:

        configured = bool(
            self.llm_service is not None
            and self.llm_service.is_configured
        )

        return {
            "name": self.config.name,
            "version": self.config.version,
            "provider": self.config.provider,
            "available_tools": self.registry.list_tools(),
            "llm_connected": configured,
            "architecture_ready": True,
            "workflow_ready": True,
            "planning_method": (
                "llm_tool_calling"
                if configured
                else "rule_based"
            ),
        }

    def investigate(
        self,
        request: AgentRequest,
    ) -> AgentResponse:

        if self.agentic_workflow is not None:

            return self.agentic_workflow.run(request)

        return self.workflow.run(request)


if __name__ == "__main__":

    from agent.mock_tools import build_mock_registry

    agent = PurvarakshaAgent(
        registry=build_mock_registry(),
    )

    request = AgentRequest(
        question="Analyze resistance trends and assess risk.",
        dataset_id="demo_dataset",
    )

    print("SYNTHETIC DATA ONLY")

    print(json.dumps(
        agent.get_capabilities(),
        indent=4,
    ))

    plan = create_plan(request, agent.config)

    print(plan.model_dump_json(indent=4))

    print(
        agent.investigate(request).model_dump_json(
            indent=4
        )
    )
