import pytest

def test_post_location_creates_session(client):
    res = client.post("/api/location", {"lat": 51.5079, "lon": -0.0877, "speed": 30}, content_type="application/json")
    assert res.status_code == 201
    data = res.json()
    assert "session_id" in data
    assert data["accepted"] is True
