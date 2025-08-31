import pytest
import time

def test_gpx_replay(client, gpx_points):
    session_id = None
    for lat, lon, speed in gpx_points:
        payload = {"lat": lat, "lon": lon, "speed": speed or 35}
        if session_id:
            payload["session_id"] = session_id
        res = client.post("/api/location", payload, content_type="application/json")
        assert res.status_code == 201
        session_id = res.json()["session_id"]

    # Final advisory after replay
    res2 = client.get(f"/api/advisory?session_id={session_id}")
    assert res2.status_code == 200
    data = res2.json()
    assert "current_speed" in data
    assert "speed_limit" in data
