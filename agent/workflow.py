"""Execute analytical investigations and collect evidence."""

import json
from time import monotonic

from agent.config import AgentConfig
from agent.planner import create_plan
from agent.schemas import (
    AgentRequest,
    AgentResponse,
    Evidence,
)
from agent.tool_registry import ToolRegistry


VALID_RISK_LEVELS = {
    "Low", "Medium", "High", "Critical",
}


class InvestigationWorkflow:

    def __init__(
        self,
        registry: ToolRegistry,
        config: AgentConfig | None = None,
    ):
        self.registry = registry
        self.config = config or AgentConfig()

    def run(
        self,
        request: AgentRequest,
    ) -> AgentResponse:

        plan = create_plan(request, self.config)

        if not plan.requires_dataset:
            return AgentResponse(
                status="not_ready",
                answer=(
                    "General AMR question answering "
                    "will be enabled after LLM integration."
                ),
                dataset_id=request.dataset_id,
                limitations=[
                    "LLM integration is pending."
                ],
            )

        if not request.dataset_id:
            return AgentResponse(
                status="needs_data",
                answer=(
                    "Please upload or select a validated "
                    "AMR dataset before starting analysis."
                ),
            )

        evidence = []
        tools_used = []
        limitations = []
        risk_level = "Unassessed"
        is_mock = False
        failed = False

        if plan.truncated:
            limitations.append(
                "Investigation plan was shortened "
                "because of execution limits."
            )

        started = monotonic()

        for tool_name in plan.tools:

            elapsed = monotonic() - started

            if elapsed >= self.config.timeout_seconds:
                limitations.append(
                    "Investigation time limit reached."
                )
                failed = True
                break

            result = self.registry.execute(
                tool_name,
                dataset_id=request.dataset_id,
                question=request.question,
            )

            tools_used.append(tool_name)

            is_mock = is_mock or result.is_mock

            if not result.success:
                failed = True

                limitations.append(
                    f"{tool_name}: "
                    f"{result.error or 'Tool failed.'}"
                )

                # Do not continue dependent analysis
                # when an earlier analytical step fails.
                break

            if not result.data:
                failed = True
                limitations.append(
                    f"{tool_name}: No evidence returned."
                )
                break

            try:
                json.dumps(
                    result.data,
                    allow_nan=False,
                )
            except (TypeError, ValueError):
                failed = True
                limitations.append(
                    f"{tool_name}: Invalid evidence format."
                )
                break

            evidence.append(
                Evidence(
                    source=tool_name,
                    description=(
                        "Demonstration tool result."
                        if result.is_mock
                        else "Analytical tool result."
                    ),
                    dataset_id=request.dataset_id,
                    values=result.data,
                )
            )

            if tool_name == "assess_risk":
                candidate = result.data.get(
                    "risk_level"
                )

                if (
                    isinstance(candidate, str)
                    and candidate in VALID_RISK_LEVELS
                ):
                    risk_level = candidate
                else:
                    limitations.append(
                        "No valid risk classification "
                        "was returned."
                    )

        if is_mock:
            limitations.append(
                "Demonstration data only. "
                "Not a real AMR surveillance finding."
            )

        if failed or plan.truncated:
            risk_level = "Unassessed"

        if not evidence:
            return AgentResponse(
                status="not_ready",
                answer=(
                    "No analytical evidence is available. "
                    "The investigation could not be completed."
                ),
                dataset_id=request.dataset_id,
                tools_used=tools_used,
                limitations=limitations,
                is_mock=is_mock,
            )

        complete = (
            not failed
            and not plan.truncated
            and len(tools_used) == len(plan.tools)
        )

        prefix = (
            "Demonstration investigation"
            if is_mock
            else "AMR investigation"
        )

        answer = (
            f"{prefix} completed."
            if complete
            else f"{prefix} partially completed."
        )

        answer += (
            f" Collected {len(evidence)} "
            "analytical evidence result(s)."
        )

        return AgentResponse(
            status="completed" if complete else "error",
            answer=answer,
            dataset_id=request.dataset_id,
            risk_level=risk_level,
            evidence=evidence,
            tools_used=tools_used,
            limitations=limitations,
            is_mock=is_mock,
        )
