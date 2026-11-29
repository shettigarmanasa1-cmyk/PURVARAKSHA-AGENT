"""Tests for natural-language AMR question answering."""

from unittest.mock import Mock

import pytest

from agent.answer_builder import (
    build_readable_answer,
)

from agent.chat_service import ChatService

from agent.llm_service import LLMServiceError

from agent.question_router import (
    classify_question,
)

from agent.schemas import (
    AgentRequest,
    AgentResponse,
    Evidence,
)


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Hello", "greeting"),
        ("What is AMR?", "general_amr"),
        ("What is antimicrobial resistance?", "general_amr"),
        ("Define antibiotic resistance", "general_amr"),
        ("What is an antibiogram?", "general_amr"),
        ("Show resistance trends", "dataset_question"),
        ("Which bacteria show increasing resistance?", "dataset_question"),
        ("Show my dataset", "dataset_question"),
        ("Calculate E. coli resistance", "dataset_question"),
        ("Forecast future resistance", "dataset_question"),
        ("Which antibiotic should I take?", "medical_request"),
        ("What dose should I take?", "medical_request"),
        ("Diagnose me", "medical_request"),
        ("Write a Java program", "unclear_question"),
    ],
)
def test_question_routing(question, expected):

    assert classify_question(question) == expected


def make_chat():

    agent = Mock()

    llm = Mock()

    llm.is_configured = True

    llm.generate_text.return_value = (
        "AMR occurs when microorganisms no longer "
        "respond effectively to antimicrobial medicines."
    )

    return ChatService(agent, llm), agent, llm


def make_request(question, dataset_id=None):

    return AgentRequest(
        question=question,
        dataset_id=dataset_id,
    )


def make_evidence_response():

    return AgentResponse(
        status="completed",
        answer="Investigation completed.",
        dataset_id="integration_demo",
        is_mock=True,
        evidence=[
            Evidence(
                source="get_dataset_summary",
                description="Synthetic dataset.",
                dataset_id="integration_demo",
                values={
                    "total_records": 6,
                    "bacteria": ["Escherichia coli"],
                    "antibiotics": ["Ciprofloxacin"],
                    "period_start": "2026-01-01",
                    "period_end": "2026-03-01",
                },
            ),
            Evidence(
                source="calculate_resistance",
                description="Synthetic resistance.",
                dataset_id="integration_demo",
                values={
                    "results": [
                        {
                            "bacteria": "Escherichia coli",
                            "antibiotic": "Ciprofloxacin",
                            "period": "2026-03-01",
                            "tested_count": 100,
                            "resistant_count": 35,
                            "resistance_percentage": 35.0,
                        }
                    ],
                },
            ),
            Evidence(
                source="analyze_trends",
                description="Synthetic trends.",
                dataset_id="integration_demo",
                values={
                    "results": [
                        {
                            "bacteria": "Escherichia coli",
                            "antibiotic": "Ciprofloxacin",
                            "first_resistance_percentage": 25.0,
                            "latest_resistance_percentage": 35.0,
                            "change_percentage_points": 10.0,
                            "direction": "increasing",
                            "status": "descriptive_comparison",
                        }
                    ],
                    "limitations": [
                        "Not a statistical significance test.",
                    ],
                },
            ),
        ],
        tools_used=[
            "get_dataset_summary",
            "calculate_resistance",
            "analyze_trends",
        ],
    )


def test_greeting():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request("Hello")
    )

    assert result.status == "completed"

    assert "PURVARAKSHA" in result.answer

    agent.investigate.assert_not_called()
    llm.generate_text.assert_not_called()


def test_general_amr_question():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request("What is AMR?")
    )

    assert result.status == "completed"

    assert "microorganisms" in result.answer

    assert result.evidence == []

    agent.investigate.assert_not_called()

    llm.generate_text.assert_called_once()


def test_general_question_with_dataset():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request(
            "What is AMR?",
            "integration_demo",
        )
    )

    assert result.status == "completed"

    assert result.evidence == []

    agent.investigate.assert_not_called()


def test_general_question_without_provider():

    chat, agent, llm = make_chat()

    llm.is_configured = False

    result = chat.answer(
        make_request("What is AMR?")
    )

    assert result.status == "not_ready"


def test_provider_failure():

    chat, agent, llm = make_chat()

    llm.generate_text.side_effect = (
        LLMServiceError("Provider failure")
    )

    result = chat.answer(
        make_request("What is AMR?")
    )

    assert result.status == "error"


def test_missing_dataset():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request("Show resistance trends")
    )

    assert result.status == "needs_data"

    agent.investigate.assert_not_called()


def test_medical_request():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request(
            "Which antibiotic should I take?"
        )
    )

    assert "healthcare professional" in result.answer

    agent.investigate.assert_not_called()
    llm.generate_text.assert_not_called()


def test_unclear_question():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request("Write a Java program")
    )

    assert "Please ask" in result.answer

    agent.investigate.assert_not_called()
    llm.generate_text.assert_not_called()


def test_dataset_question():

    chat, agent, llm = make_chat()

    agent.investigate.return_value = (
        make_evidence_response()
    )

    result = chat.answer(
        make_request(
            "Show resistance trends",
            "integration_demo",
        )
    )

    assert result.status == "completed"

    assert len(result.evidence) == 3

    assert "35.0%" in result.answer

    assert "+10 percentage points" in result.answer

    agent.investigate.assert_called_once()

    llm.generate_text.assert_not_called()


def test_preserve_evidence():

    chat, agent, llm = make_chat()

    original = make_evidence_response()

    agent.investigate.return_value = original

    result = chat.answer(
        make_request(
            "Show resistance trends",
            "integration_demo",
        )
    )

    assert result.evidence == original.evidence

    assert result.tools_used == original.tools_used

    assert result.risk_level == original.risk_level


def test_failed_investigation():

    chat, agent, llm = make_chat()

    agent.investigate.return_value = AgentResponse(
        status="error",
        answer="Analytical tool failed.",
    )

    result = chat.answer(
        make_request(
            "Show resistance trends",
            "integration_demo",
        )
    )

    assert result.status == "error"

    assert result.answer == "Analytical tool failed."


def test_synthetic_disclosure():

    answer = build_readable_answer(
        make_evidence_response()
    )

    assert "SYNTHETIC DEMONSTRATION ONLY" in answer


def test_resistance_denominator():

    answer = build_readable_answer(
        make_evidence_response()
    )

    assert "35 of 100 tested" in answer


def test_trend_explanation():

    answer = build_readable_answer(
        make_evidence_response()
    )

    assert "25.0% to 35.0%" in answer

    assert "+10 percentage points" in answer


def test_limitations_preserved():

    answer = build_readable_answer(
        make_evidence_response()
    )

    assert "Not a statistical significance test" in answer


def test_unassessed_risk():

    answer = build_readable_answer(
        make_evidence_response()
    )

    assert "risk has not been assessed" in answer


def test_no_evidence():

    result = AgentResponse(
        status="completed",
        answer="Completed.",
    )

    answer = build_readable_answer(result)

    assert "No analytical evidence" in answer


def test_risk_explanation():

    result = AgentResponse(
        status="completed",
        answer="Completed.",
        risk_level="High",
        is_mock=True,
        evidence=[
            Evidence(
                source="assess_risk",
                description="Synthetic risk test.",
                values={
                    "risk_level": "High",
                    "method": "Synthetic test method",
                    "reasons": [
                        "Synthetic supporting reason",
                    ],
                },
            )
        ],
    )

    answer = build_readable_answer(result)

    assert "Surveillance risk: High" in answer

    assert "Synthetic supporting reason" in answer


def test_insufficient_trend_data():

    result = AgentResponse(
        status="completed",
        answer="Completed.",
        evidence=[
            Evidence(
                source="analyze_trends",
                description="Insufficient data test.",
                values={
                    "results": [
                        {
                            "bacteria": "Escherichia coli",
                            "antibiotic": "Ciprofloxacin",
                            "status": "insufficient_data",
                            "reason": "Only one period available.",
                        }
                    ]
                },
            )
        ],
    )

    answer = build_readable_answer(result)

    assert "insufficient data" in answer

    assert "Only one period available" in answer


def test_general_education_disclosure():

    chat, agent, llm = make_chat()

    result = chat.answer(
        make_request("What is AMR?")
    )

    assert any(
        "No surveillance dataset" in item
        for item in result.limitations
    )
