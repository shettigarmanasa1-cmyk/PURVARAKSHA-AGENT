import json

import pandas as pd
import pytest

from ml_risk.final_real_evaluation import (
    extended_metrics,
    error_by_resistance_band,
)

from ml_risk.research_interface import (
    ALLOWED_TOOLS,
    research_response,
)


def test_extended_metrics():

    result = extended_metrics(
        [20, 40],
        [22, 38],
    )

    assert result["mae_pp"] == 2
    assert result["rmse_pp"] == 2
    assert result["mean_signed_error_pp"] == 0

    assert result["wape_percent"] == pytest.approx(
        100 * 4 / 60
    )


def test_zero_actual():

    result = extended_metrics(
        [0, 0],
        [0, 5],
    )

    assert result["wape_percent"] is None
    assert result["mape_percent"] is None
    assert result["smape_percent"] == 100


def test_near_zero():

    result = extended_metrics(
        [0.1, 50],
        [0.5, 51],
    )

    assert result["near_zero_actual_count"] == 1
    assert result["mape_percent"] > 100
    assert result["mae_pp"] < 1


def test_signed_bias():

    result = extended_metrics(
        [20, 30],
        [22, 34],
    )

    assert result["mean_signed_error_pp"] == 3
    assert result["overpredictions"] == 2


def test_invalid_range():

    with pytest.raises(ValueError):

        extended_metrics(
            [20],
            [110],
        )


def test_band_analysis():

    frame = pd.DataFrame({
        "actual": [0.5, 5, 20, 50, 80],
        "selected_prediction": [1, 6, 21, 51, 81],
    })

    results = error_by_resistance_band(frame)

    assert len(results) == 5

    assert sum(
        item["observations"]
        for item in results
    ) == 5


@pytest.fixture
def research_report(tmp_path):

    report = {
        "synthetic": False,
        "evaluation_status": "EXPLORATORY_REAL_DATA",
        "production_approved": False,
        "dataset_count": 8,
        "research_inventory_records": 8506,
        "forecast_holdout_year": 2024,
        "forecast_holdout_observations": 35,
        "new_independent_holdout_observations": 0,
        "selected_model_metrics": {
            "mae_pp": 2.5,
        },
        "model_comparison": {},
        "resistance_band_analysis": [],
        "model_selection_distribution": {},
        "limitations": [
            "Exploratory test fixture."
        ],
    }

    path = tmp_path / "report.json"

    path.write_text(
        json.dumps(report),
        encoding="utf-8",
    )

    return path


@pytest.mark.parametrize("tool", ALLOWED_TOOLS)
def test_research_tools(tool, research_report):

    response = research_response(
        tool,
        report_path=research_report,
    )

    assert response["success"] is True
    assert response["production_approved"] is False
    assert response["clinical_use"] is False


def test_unknown_tool(research_report):

    with pytest.raises(ValueError):

        research_response(
            "unknown_tool",
            report_path=research_report,
        )


def test_synthetic_report_rejected(research_report):

    report = json.loads(
        research_report.read_text()
    )

    report["synthetic"] = True

    research_report.write_text(
        json.dumps(report)
    )

    with pytest.raises(ValueError):

        research_response(
            ALLOWED_TOOLS[0],
            report_path=research_report,
        )


def test_production_claim_rejected(research_report):

    report = json.loads(
        research_report.read_text()
    )

    report["production_approved"] = True

    research_report.write_text(
        json.dumps(report)
    )

    with pytest.raises(ValueError):

        research_response(
            ALLOWED_TOOLS[0],
            report_path=research_report,
        )
