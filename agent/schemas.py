"""Validated data structures for the AMR agent."""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


RiskLevel = Literal[
    "Low",
    "Medium",
    "High",
    "Critical",
    "Unassessed",
]


class AgentRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    dataset_id: str | None = Field(
        default=None,
        max_length=128,
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 3:
            raise ValueError("Enter a meaningful question.")

        return value

    @field_validator("dataset_id")
    @classmethod
    def validate_dataset_id(cls, value):
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Dataset ID cannot be empty.")

        return value


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    is_mock: bool = False


class Evidence(BaseModel):
    source: str
    description: str
    dataset_id: str | None = None
    values: dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    status: Literal[
        "completed",
        "not_ready",
        "needs_data",
        "error",
    ]

    answer: str
    dataset_id: str | None = None
    risk_level: RiskLevel = "Unassessed"

    evidence: list[Evidence] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    is_mock: bool = False

    disclaimer: str = (
        "For public-health surveillance and early warning only. "
        "Not for individual patient diagnosis or antibiotic prescription."
    )
