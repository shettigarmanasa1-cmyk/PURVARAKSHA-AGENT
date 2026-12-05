from fastapi.testclient import TestClient
from backend.agent_api import create_app


def test_member1_discovery_capabilities():

    with TestClient(create_app()) as client:
        response = client.get("/api/agent/capabilities")

    assert response.status_code == 200

    result = response.json()

    assert set(result["connected_data_discovery_tools"]) == {
        "get_amr_data_source",
        "get_data_service_status",
        "get_synthetic_data_provenance",
        "get_synthetic_data_quality",
        "get_synthetic_dataset_summary",
        "list_amr_data_sources",
    }

    assert result["data_discovery_read_only"] is True
    assert result["data_discovery_requires_dataset"] is False
    assert "connected_analytical_tools" in result
    assert result["prototype"] is True
