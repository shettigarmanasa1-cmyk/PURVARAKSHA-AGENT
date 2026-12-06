import json

import pytest

from agent.data_demo import build_demo_repository
from agent.data_repository import DatasetRepository

from ml_risk.anomaly_detection import detect_anomalies
from ml_risk.forecasting import forecast_resistance
from ml_risk.risk_assessment import assess_risk
from ml_risk.early_warning import get_early_warnings
from ml_risk.explainability import explain_risk
from ml_risk.handlers import build_ml_handlers


def make_dataset(
    counts,
    tested=100,
    ast_standard="CLSI",
):
    records = []

    for index, resistant in enumerate(counts):
        year = 2020 + index // 12
        month = index % 12 + 1

        records.append({
            "period": f"{year:04d}-{month:02d}-01",
            "bacteria": "Escherichia coli",
            "antibiotic": "Ciprofloxacin",
            "location": "Synthetic Test Region",
            "ast_standard": ast_standard,
            "tested_count": tested,
            "resistant_count": resistant,
            "intermediate_count": 0,
            "susceptible_count": tested - resistant,
        })

    return DatasetRepository().ingest({
        "dataset_id": "member3_test",
        "name": "Member 3 synthetic test data",
        "source": "Generated automated test data",
        "is_synthetic": True,
        "records": records,
    })


def test_anomaly_detected():
    data = make_dataset([20, 21, 19, 20, 50])
    row = detect_anomalies(data)["results"][0]

    assert row["is_anomaly"] is True


def test_no_anomaly():
    data = make_dataset([20, 21, 19, 20, 21])
    row = detect_anomalies(data)["results"][0]

    assert row["is_anomaly"] is False


def test_anomaly_insufficient_history():
    data = make_dataset([20, 25, 30])
    row = detect_anomalies(data)["results"][0]

    assert row["status"] == "insufficient_data"
    assert row["is_anomaly"] is None


def test_anomaly_zero_variance():
    data = make_dataset([20, 20, 20, 20, 50])
    row = detect_anomalies(data)["results"][0]

    assert row["is_anomaly"] is True


def test_anomaly_downward_change():
    data = make_dataset([50, 50, 50, 50, 20])
    row = detect_anomalies(data)["results"][0]

    assert row["is_anomaly"] is False


def test_forecast_available():
    data = make_dataset([10, 15, 20, 25, 30, 35])
    row = forecast_resistance(data)["results"][0]

    assert row["status"] == "exploratory_forecast"
    assert 0 <= row["predicted_resistance_percentage"] <= 100


def test_forecast_insufficient_data():
    data = make_dataset([10, 20, 30])
    row = forecast_resistance(data)["results"][0]

    assert row["status"] == "insufficient_data"


def test_forecast_metrics():
    data = make_dataset([10, 15, 20, 25, 30, 35])
    row = forecast_resistance(data)["results"][0]

    metrics = row["evaluation"]

    assert metrics["linear_mae_pp"] >= 0
    assert metrics["linear_rmse_pp"] >= 0
    assert metrics["validation_points"] == 3


def test_linear_model_selection():
    data = make_dataset([10, 15, 20, 25, 30, 35])
    row = forecast_resistance(data)["results"][0]

    assert row["model"] == "LinearRegression"
    assert row["evaluation"]["linear_beats_baseline"]


def test_persistence_fallback():
    data = make_dataset([30, 30, 30, 30, 30, 30])
    row = forecast_resistance(data)["results"][0]

    assert row["model"] == "PersistenceBaseline"
    assert row["predicted_resistance_percentage"] == 30


def test_forecast_bounds():
    data = make_dataset([50, 60, 70, 80, 90, 100])
    row = forecast_resistance(data)["results"][0]

    assert 0 <= row["predicted_resistance_percentage"] <= 100


@pytest.mark.parametrize(
    "count,expected",
    [
        (10, "Low"),
        (30, "Medium"),
        (60, "High"),
        (80, "Critical"),
    ],
)
def test_risk_levels(count, expected):
    data = make_dataset([count])

    assert assess_risk(data)["risk_level"] == expected


def test_small_sample_unassessed():
    data = make_dataset([8], tested=10)

    assert assess_risk(data)["risk_level"] == "Unassessed"


def test_unknown_ast_unassessed():
    data = make_dataset(
        [80],
        ast_standard="Unknown",
    )

    assert assess_risk(data)["risk_level"] == "Unassessed"


def test_risk_escalation():
    data = make_dataset([20, 35])

    assert assess_risk(data)["risk_level"] == "High"


def test_risk_reasons():
    data = make_dataset([60])
    result = assess_risk(data)

    assert result["reasons"]
    assert result["method"]


def test_explanation():
    data = make_dataset([60])
    row = assess_risk(data)["results"][0]

    explanation = explain_risk(row)

    assert "60.00%" in explanation
    assert "High" in explanation


def test_early_warning():
    data = make_dataset([80])
    result = get_early_warnings(data)

    assert result["alert_count"] == 1
    assert result["alerts"][0]["risk_level"] == "Critical"


def test_low_risk_no_alert():
    data = make_dataset([10])

    assert get_early_warnings(data)["alert_count"] == 0


def test_alert_provenance():
    data = make_dataset([80])
    alert = get_early_warnings(data)["alerts"][0]

    assert alert["synthetic"] is True


def test_stable_alert_id():
    data = make_dataset([80])

    first = get_early_warnings(data)["alerts"][0]
    second = get_early_warnings(data)["alerts"][0]

    assert first["alert_id"] == second["alert_id"]


def test_all_handler_names():
    assert set(build_ml_handlers()) == {
        "calculate_resistance",
        "analyze_trends",
        "detect_anomalies",
        "forecast_resistance",
        "assess_risk",
        "get_early_warnings",
    }


def test_handler_json_compatibility():
    data = make_dataset([10, 15, 20, 25, 30, 80])

    for handler in build_ml_handlers().values():
        result = handler(
            dataset=data,
            question="Analyze AMR resistance",
        )

        assert isinstance(result, dict)
        assert result

        json.dumps(result, allow_nan=False)


def test_member2_demo_compatibility():
    data = build_demo_repository().get(
        "integration_demo"
    )

    for handler in build_ml_handlers().values():
        result = handler(
            dataset=data,
            question="Analyze this dataset",
        )

        assert isinstance(result, dict)

        json.dumps(result, allow_nan=False)
