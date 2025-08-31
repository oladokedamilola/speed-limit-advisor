import pytest

def test_speed_limit_query(client):
    res = client.get("/api/speed-limit?lat=51.5079&lon=-0.0877")
    assert res.status_code == 200
    data = res.json()
    assert "speed_limit" in data
    assert "source" in data
