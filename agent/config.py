"""Configuration for the PURVARAKSHA AI agent."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentConfig:
    name: str = "PURVARAKSHA AGENT"
    version: str = "0.1.0"
    provider: str = "gemini"
    max_tool_calls: int = 8
    max_iterations: int = 6
    timeout_seconds: int = 60

    def __post_init__(self):
        if self.max_tool_calls < 1:
            raise ValueError("max_tool_calls must be positive.")

        if self.max_iterations < 1:
            raise ValueError("max_iterations must be positive.")

        if self.timeout_seconds < 1:
            raise ValueError("timeout_seconds must be positive.")
