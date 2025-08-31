# Speed Limit Advisor

A real-time speed limit advisory system built with **Python, Django, Bootstrap 5, Leaflet.js, and Django Channels**. This system detects your current location using GPS, fetches speed limits from OpenStreetMap, and provides live advisory alerts when the driver exceeds the speed limit.  

---

## Features

- **Real-Time GPS Tracking**: Uses the browser Geolocation API to track current speed.
- **Speed Limit Detection**: Fetches speed limit data from OpenStreetMap and caches it locally.
- **Advisory Alerts**: Visual alerts (color change) and audio alerts when overspeeding.
- **Responsive UI**: Built with Bootstrap 5 for desktop and mobile.
- **Interactive Map**: Leaflet.js shows current location and road.
- **WebSocket Updates**: Django Channels provides instant advisory updates without page refresh.
- **Fallback Logic**: Default speed limits applied when OSM data is missing (urban/rural/motorway).

---

## Tech Stack

- Python 3.x
- Django 4.x
- Django REST Framework
- Django Channels
- SQLite (prototype)
- Bootstrap 5
- Leaflet.js
- JavaScript (Fetch API, Web Audio API)
- OpenStreetMap Overpass API

---

## Project Structure

```

speed\_advisor/
├─ location/
│  ├─ models.py
│  ├─ views.py
│  ├─ urls.py
│  ├─ consumers.py
│  ├─ services.py
│  └─ templates/
│     ├─ base.html
│     ├─ base\_user.html
│     └─ dashboard.html
├─ speed\_advisor/
│  ├─ settings.py
│  ├─ asgi.py
│  └─ urls.py
├─ manage.py
└─ README.md

````

---

## Setup Instructions

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd speed_advisor
````

2. **Create a virtual environment**

```bash
python -m venv venv
source venv/bin/activate   # Linux/macOS
venv\Scripts\activate      # Windows
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

4. **Apply migrations**

```bash
python manage.py migrate
```

5. **Run the development server**

```bash
python manage.py runserver
```

6. **Access the dashboard**
   Open `http://127.0.0.1:8000/dashboard` in your browser.

---

## Running Tests

We use `pytest` for unit and integration tests:

```bash
pytest -v
```

* Includes **GPX simulation tests** for GPS replay.

---

## GPX Simulation (Optional)

Simulate a moving vehicle with a GPX file:

```python
from speed_limits.utils.gpx_replay import replay_gpx
replay_gpx("tests/fixtures/sample_route.gpx", driver_id="test_driver")
```

This feeds GPS points to the backend to test speed limit advisory in real-time.

---

## Notes

* **WebSocket** updates use Django Channels. For production, configure **channels\_redis**.
* Audio alerts are implemented using the **Web Audio API**.
* Default speed rules are applied when OpenStreetMap data is unavailable.

---

## Future Improvements

* Multi-user real-time monitoring.
* Enhanced road type detection for better default speeds.
* Polyline tracking for trip history on map.
* Mobile app integration.
* Deployment with Docker and Redis for production scalability.

---

## License

This project is licensed under the MIT License.

---

## Acknowledgements

* OpenStreetMap for road and speed limit data.
* Django and Django Channels for the backend framework.
* Leaflet.js for map visualization.
* Bootstrap 5 for responsive UI design.

```
