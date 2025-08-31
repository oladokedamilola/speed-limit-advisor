import pytest

def test_advisory_flow(client):
    # Post a location → create session
    res = client.post("/api/location", {"lat": 51.5079, "lon": -0.0877, "speed": 40}, content_type="application/json")
    session_id = res.json()["session_id"]

    # Now get advisory
    res2 = client.get(f"/api/advisory?session_id={session_id}")
    assert res2.status_code == 200
    data = res2.json()
    assert "current_speed" in data
    assert "speed_limit" in data
    assert "is_overspeed" in data
