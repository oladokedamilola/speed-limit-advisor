import os
import pytest
from django.test import Client
import gpxpy

@pytest.fixture
def client():
    """Django test client."""
    return Client()

@pytest.fixture
def gpx_points():
    """
    Load GPS track points from a test GPX file.
    Returns list of (lat, lon, speed_kmh).
    """
    path = os.path.join(os.path.dirname(__file__), "fixtures", "sample_route.gpx")
    with open(path, "r") as f:
        gpx = gpxpy.parse(f)
    points = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                # If GPX has speed extension, else compute from timestamps
                speed_kmh = getattr(point, "speed", None)
                if speed_kmh:
                    speed_kmh = speed_kmh * 3.6  # m/s → km/h
                points.append((point.latitude, point.longitude, speed_kmh))
    return points
