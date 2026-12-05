"""Integrated Member 3 analytical handlers."""

from functools import wraps

from ml_risk.resistance import calculate_resistance
from ml_risk.trend_analysis import analyze_trends
from ml_risk.anomaly_detection import detect_anomalies
from ml_risk.forecasting import forecast_resistance
from ml_risk.risk_assessment import assess_risk
from ml_risk.early_warning import get_early_warnings
from ml_risk.query_filter import filter_dataset
from ml_risk.response_budget import limit_response


def integrated_handler(function):

    @wraps(function)
    def handler(dataset, question=""):
        filtered, scope = filter_dataset(
            dataset,
            question,
        )

        result = function(
            dataset=filtered,
            question=question,
        )

        result = dict(result)

        result["query_scope"] = scope

        result["provenance"] = {
            "dataset_id": dataset.dataset_id,
            "source": dataset.source,
            "synthetic": dataset.is_synthetic,
        }

        return limit_response(result)

    return handler


def build_ml_handlers():
    functions = {
        "calculate_resistance": calculate_resistance,
        "analyze_trends": analyze_trends,
        "detect_anomalies": detect_anomalies,
        "forecast_resistance": forecast_resistance,
        "assess_risk": assess_risk,
        "get_early_warnings": get_early_warnings,
    }

    return {
        name: integrated_handler(function)
        for name, function in functions.items()
    }
