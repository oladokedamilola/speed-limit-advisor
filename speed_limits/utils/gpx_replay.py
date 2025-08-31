import gpxpy
import requests
import time

API_LOCATION_URL = "http://127.0.0.1:8000/api/location"

def replay_gpx(file_path: str, session_id: int = None, driver_id: str = "simulator", delay: float = 0.5):
    """
    Replay GPX track by posting each point to /location endpoint.
    delay: seconds between points to simulate time
    """
    with open(file_path, "r") as f:
        gpx = gpxpy.parse(f)

    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                payload = {
                    "lat": point.latitude,
                    "lon": point.longitude,
                    "speed": getattr(point, "speed", None) * 3.6 if getattr(point, "speed", None) else 35,
                }
                if session_id:
                    payload["session_id"] = session_id
                else:
                    payload["driver_id"] = driver_id

                resp = requests.post(API_LOCATION_URL, json=payload)
                if resp.status_code != 201:
                    print(f"Failed at point {point.latitude},{point.longitude}: {resp.text}")
                else:
                    session_id = resp.json().get("session_id", session_id)
                time.sleep(delay)
    print(f"GPX replay finished. Session ID: {session_id}")
