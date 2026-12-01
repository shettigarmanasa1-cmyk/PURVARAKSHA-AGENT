"""Member 3 tools compatible with Member 2's agent contract."""

from ml_risk.resistance import calculate_resistance
from ml_risk.trend_analysis import analyze_trends
from ml_risk.anomaly_detection import detect_anomalies
from ml_risk.forecasting import forecast_resistance
from ml_risk.risk_assessment import assess_risk
from ml_risk.early_warning import get_early_warnings


def build_ml_handlers():
    return {
        "calculate_resistance": calculate_resistance,
        "analyze_trends": analyze_trends,
        "detect_anomalies": detect_anomalies,
        "forecast_resistance": forecast_resistance,
        "assess_risk": assess_risk,
        "get_early_warnings": get_early_warnings,
    }
