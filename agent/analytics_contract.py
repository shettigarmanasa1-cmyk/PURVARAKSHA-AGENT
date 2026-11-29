"""Contract for connecting AMR analytical modules."""

from typing import Any, Protocol

from agent.data_contract import AMRDataset


ANALYTICAL_TOOLS = {
    "calculate_resistance":
        "Calculate resistance from validated S/I/R counts.",

    "analyze_trends":
        "Compare resistance across surveillance periods.",

    "detect_anomalies":
        "Detect unusual resistance patterns.",

    "forecast_resistance":
        "Forecast future resistance with model limitations.",

    "assess_risk":
        "Retrieve evidence-based surveillance risk.",

    "get_early_warnings":
        "Retrieve surveillance early-warning alerts.",
}


class AnalyticsHandler(Protocol):

    def __call__(
        self,
        dataset: AMRDataset,
        question: str,
    ) -> dict[str, Any]:

        ...


class AnalyticsUnavailableError(RuntimeError):
    """Requested analytical module is unavailable."""
