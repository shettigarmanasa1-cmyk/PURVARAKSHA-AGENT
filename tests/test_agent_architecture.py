"""Tests for Task 1 agent architecture."""

import pytest

from pydantic import ValidationError

from agent.config import AgentConfig
from agent.core import PurvarakshaAgent
from agent.schemas import (
    AgentRequest,
    AgentResponse,
    ToolResult,
)
from agent.tool_registry import (
    ToolRegistry,
    ToolDefinition,
    build_default_registry,
)


def test_agent_configuration():
    config = AgentConfig()
    assert config.name == "PURVARAKSHA AGENT"
    assert config.max_tool_calls == 8


def test_invalid_configuration():
    with pytest.raises(ValueError):
        AgentConfig(max_tool_calls=0)


def test_valid_request():
    request = AgentRequest(
        question="Analyze AMR trends.",
        dataset_id="dataset_001",
    )

    assert request.dataset_id == "dataset_001"


def test_empty_question():
    with pytest.raises(ValidationError):
        AgentRequest(question="   ")


def test_empty_dataset_id():
    with pytest.raises(ValidationError):
        AgentRequest(
            question="Analyze AMR trends.",
            dataset_id=" ",
        )


def test_invalid_risk_level():
    with pytest.raises(ValidationError):
        AgentResponse(
            status="completed",
            answer="Example",
            risk_level="Extreme",
        )


def test_default_tools():
    registry = build_default_registry()
    assert len(registry.list_tools()) == 7


def test_unknown_tool():
    registry = ToolRegistry()
    result = registry.execute("unknown_tool")

    assert result.success is False


def test_placeholder_tool():
    registry = build_default_registry()
    result = registry.execute("analyze_trends")

    assert result.success is False
    assert result.is_mock is True
    assert result.data == {}


def test_custom_tool():
    registry = ToolRegistry()

    def handler():
        return ToolResult(
            tool_name="test_tool",
            success=True,
            data={"test": True},
            is_mock=True,
        )

    registry.register(
        ToolDefinition(
            name="test_tool",
            description="Test analytical tool.",
            handler=handler,
        )
    )

    result = registry.execute("test_tool")
    assert result.success is True
    assert result.data["test"] is True


def test_duplicate_tool():
    registry = ToolRegistry()

    tool = ToolDefinition(
        name="test_tool",
        description="Test tool.",
        handler=lambda: None,
    )

    registry.register(tool)

    with pytest.raises(ValueError):
        registry.register(tool)


def test_agent_capabilities():
    agent = PurvarakshaAgent()
    capabilities = agent.get_capabilities()

    assert capabilities["architecture_ready"] is True
    assert capabilities["llm_connected"] is False


def test_agent_response():
    agent = PurvarakshaAgent()

    response = agent.investigate(
        AgentRequest(
            question="Analyze resistance patterns.",
            dataset_id="dataset_001",
        )
    )

    assert response.status == "not_ready"
    assert response.risk_level == "Unassessed"
    assert response.evidence == []
    assert response.dataset_id == "dataset_001"


def test_system_prompt():
    agent = PurvarakshaAgent()

    assert "Never invent" in agent.system_prompt
    assert "antibiotic prescriptions" in agent.system_prompt
