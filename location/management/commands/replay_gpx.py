import time
import requests
import gpxpy
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Replay a GPX track into the Speed Advisor backend"

    def add_arguments(self, parser):
        parser.add_argument("gpx_file", type=str, help="Path to GPX file")
        parser.add_argument("--server", type=str, default="http://127.0.0.1:8000",
                            help="Backend server base URL")
        parser.add_argument("--delay", type=float, default=1.0,
                            help="Delay between points in seconds (default=1.0)")

    def handle(self, *args, **options):
        gpx_file = options["gpx_file"]
        server_url = options["server"]
        delay = options["delay"]

        self.stdout.write(self.style.SUCCESS(f"Loading GPX file: {gpx_file}"))

        with open(gpx_file, "r") as f:
            gpx = gpxpy.parse(f)

        session_id = None
        point_count = 0

        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    speed_kmh = getattr(point, "speed", None)
                    if speed_kmh:
                        speed_kmh = speed_kmh * 3.6  # convert m/s → km/h
                    else:
                        speed_kmh = 35  # fallback speed if not in GPX

                    payload = {
                        "lat": point.latitude,
                        "lon": point.longitude,
                        "speed": speed_kmh
                    }
                    if session_id:
                        payload["session_id"] = session_id

                    try:
                        res = requests.post(f"{server_url}/api/location", json=payload)
                        if res.status_code == 201:
                            data = res.json()
                            session_id = data.get("session_id", session_id)
                            point_count += 1
                            self.stdout.write(f"→ Sent point {point_count}: "
                                              f"({point.latitude}, {point.longitude}) "
                                              f"speed={speed_kmh:.1f} km/h")
                        else:
                            self.stderr.write(f"Failed ({res.status_code}): {res.text}")
                    except requests.RequestException as e:
                        self.stderr.write(f"Request error: {e}")

                    time.sleep(delay)

        self.stdout.write(self.style.SUCCESS(
            f"Replay complete: {point_count} points sent (session_id={session_id})"
        ))

        # Get final advisory
        if session_id:
            try:
                advisory = requests.get(f"{server_url}/api/advisory?session_id={session_id}")
                if advisory.status_code == 200:
                    self.stdout.write(self.style.WARNING("Final Advisory:"))
                    self.stdout.write(str(advisory.json()))
            except requests.RequestException:
                pass
