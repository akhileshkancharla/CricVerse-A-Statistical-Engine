from fastapi.testclient import TestClient

from backend.gateway.main import app


client = TestClient(app)


def test_tactical_contract_requires_eleven_eligible_players():
    response = client.post("/api/v1/tactical-xi/recommendations", json={"team_id": "00000000-0000-0000-0000-000000000001", "opposition_id": "00000000-0000-0000-0000-000000000002", "venue_id": "00000000-0000-0000-0000-000000000003", "eligible_player_ids": ["00000000-0000-0000-0000-000000000004"]})
    assert response.status_code == 422


def test_claim_contract_rejects_user_supplied_observation_shape():
    response = client.post("/api/v1/claims/evaluate", json={"subject": "Spinners", "metric": "economy", "observed_value": 6.8})
    assert response.status_code == 422
