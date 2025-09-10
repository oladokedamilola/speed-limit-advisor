# location/views.py
import math
import json
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
from .models import DriverSession, LocationRecord, DrivingAlert, SpeedLimitCache

DEFAULT_SPEED_LIMIT = 50  # fallback km/h

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate the great circle distance between two points on the earth."""
    # Convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371000  # Radius of earth in meters
    return c * r

def calculate_bearing(lat1, lon1, lat2, lon2):
    """Return heading in degrees from point1 to point2."""
    lat1_rad, lat2_rad = math.radians(lat1), math.radians(lat2)
    d_lon_rad = math.radians(lon2 - lon1)
    x = math.sin(d_lon_rad) * math.cos(lat2_rad)
    y = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(d_lon_rad)
    bearing = math.degrees(math.atan2(x, y))
    return (bearing + 360) % 360

def fetch_speed_limit_osm(lat, lon):
    """Fetch speed limit from OSM Overpass API for nearby roads."""
    # Fixed Overpass query
    query = f"""
    [out:json];
    way(around:25,{lat},{lon})["highway"];
    (._;>;);
    out tags;
    """
    url = "https://overpass-api.de/api/interpreter"
    try:
        response = requests.post(url, data={'data': query}, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        for element in data.get("elements", []):
            if element.get("type") == "way" and "tags" in element:
                tags = element["tags"]
                if "maxspeed" in tags:
                    try:
                        # Extract numbers from maxspeed value (handle "50", "50 mph", etc.)
                        speed_str = ''.join(filter(str.isdigit, tags["maxspeed"]))
                        if speed_str:
                            return int(speed_str)
                    except (ValueError, TypeError):
                        continue
    except Exception as e:
        print(f"Error fetching speed limit from OSM: {e}")
    
    return DEFAULT_SPEED_LIMIT

def get_cached_speed_limit(lat, lon, threshold_m=50):
    """Return cached speed limit if within threshold distance (meters)."""
    caches = SpeedLimitCache.objects.all()
    for cache in caches:
        distance_m = haversine_distance(lat, lon, cache.lat, cache.lon)
        if distance_m <= threshold_m:
            return cache.speed_limit
    return None

def cache_speed_limit(lat, lon, speed_limit):
    """Cache a speed limit with proper error handling."""
    try:
        SpeedLimitCache.objects.create(lat=lat, lon=lon, speed_limit=speed_limit)
    except Exception as e:
        print(f"Error caching speed limit: {e}")

@require_http_methods(["POST"])
@csrf_exempt
def report_location(request, session_id):
    """
    New endpoint that matches the working template's API call.
    This replaces the older update_location endpoint for the frontend.
    """
    try:
        # Get session - session_id is an integer
        try:
            session = DriverSession.objects.get(id=int(session_id), active=True)
        except (ValueError, DriverSession.DoesNotExist):
            return JsonResponse({"error": "Invalid or inactive session"}, status=400)
        
        # Parse request data
        data = json.loads(request.body)
        lat = float(data.get("lat"))
        lon = float(data.get("lon"))
        speed = float(data.get("speed", 0))
        
        # Get last location for direction calculation
        last_location = session.locations.order_by("-timestamp").first()

        direction_changed = False
        heading = None
        
        if last_location:
            heading = calculate_bearing(
                last_location.latitude, 
                last_location.longitude, 
                lat, 
                lon
            )
            prev_heading = last_location.heading_deg
            if prev_heading is not None:
                diff = abs(heading - prev_heading)
                if diff > 180:
                    diff = 360 - diff
                if diff > 30:  # Significant direction change
                    direction_changed = True

        # Create new location record
        loc = LocationRecord.objects.create(
            driver_session=session,
            latitude=lat,
            longitude=lon,
            speed_kmh=speed,
            heading_deg=heading
        )

        # Get speed limit from cache or OSM
        speed_limit = get_cached_speed_limit(lat, lon)
        if speed_limit is None:
            speed_limit = fetch_speed_limit_osm(lat, lon)
            cache_speed_limit(lat, lon, speed_limit)

        # Check for over-speed (using the same logic as before)
        buffer_kmh = 5.0
        alert_triggered = speed > speed_limit + buffer_kmh
        
        if alert_triggered:
            DrivingAlert.objects.create(
                location=loc,
                speed_limit=speed_limit,
                alert_triggered=True,
                buffer_kmh=buffer_kmh
            )

        # Return response in the format expected by the working template
        return JsonResponse({
            "driver_speed": speed,
            "speed_limit": speed_limit,
            "alert": alert_triggered,
            "location_id": loc.id
        })
        
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except ValueError as e:
        return JsonResponse({"error": f"Invalid data: {str(e)}"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def update_location(request):
    """Keep this for backward compatibility if needed."""
    try:
        data = json.loads(request.body)
        lat = float(data.get("lat"))
        lon = float(data.get("lon"))
        speed = float(data.get("speed", 0))
        driver_id = data.get("driver_id")
        
        if not driver_id:
            return JsonResponse({"error": "driver_id is required"}, status=400)

        # Get or create active session
        session, created = DriverSession.objects.get_or_create(
            driver_id=driver_id, 
            active=True
        )
        
        # Get last location for direction calculation
        last_location = session.locations.order_by("-timestamp").first()

        direction_changed = False
        heading = None
        
        if last_location:
            heading = calculate_bearing(
                last_location.latitude, 
                last_location.longitude, 
                lat, 
                lon
            )
            prev_heading = last_location.heading_deg
            if prev_heading is not None:
                diff = abs(heading - prev_heading)
                if diff > 180:
                    diff = 360 - diff
                if diff > 30:  # Significant direction change
                    direction_changed = True

        # Create new location record
        loc = LocationRecord.objects.create(
            driver_session=session,
            latitude=lat,
            longitude=lon,
            speed_kmh=speed,
            heading_deg=heading
        )

        # Get speed limit from cache or OSM
        speed_limit = get_cached_speed_limit(lat, lon)
        if speed_limit is None:
            speed_limit = fetch_speed_limit_osm(lat, lon)
            cache_speed_limit(lat, lon, speed_limit)

        # Check for over-speed
        buffer_kmh = 5.0
        alert_triggered = speed > speed_limit + buffer_kmh
        
        if alert_triggered:
            DrivingAlert.objects.create(
                location=loc,
                speed_limit=speed_limit,
                alert_triggered=True,
                buffer_kmh=buffer_kmh
            )

        return JsonResponse({
            "direction_changed": direction_changed,
            "heading": heading,
            "speed_limit": speed_limit,
            "alert_triggered": alert_triggered,
            "location_id": loc.id
        })
        
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except ValueError as e:
        return JsonResponse({"error": f"Invalid data: {str(e)}"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)

@require_http_methods(["POST"])
@csrf_exempt
def save_alert(request):
    """Save driving alert."""
    try:
        data = json.loads(request.body)
        location_id = data.get("location_id")
        speed_limit = float(data.get("speed_limit"))
        actual_speed = float(data.get("speed"))
        buffer_kmh = float(data.get("buffer_kmh", 5.0))
        
        location = LocationRecord.objects.get(id=location_id)
        triggered = actual_speed > speed_limit + buffer_kmh
        
        DrivingAlert.objects.create(
            location=location,
            speed_limit=speed_limit,
            alert_triggered=triggered,
            buffer_kmh=buffer_kmh
        )
        
        return JsonResponse({"status": "saved", "alert_triggered": triggered})
        
    except LocationRecord.DoesNotExist:
        return JsonResponse({"error": "Location not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@require_http_methods(["GET"])
def get_speed_limit(request):
    """Get speed limit for coordinates."""
    try:
        lat = float(request.GET.get("lat"))
        lon = float(request.GET.get("lon"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid coordinates"}, status=400)

    speed_limit = get_cached_speed_limit(lat, lon)
    if speed_limit is None:
        speed_limit = fetch_speed_limit_osm(lat, lon)
        cache_speed_limit(lat, lon, speed_limit)

    return JsonResponse({"speed_limit": speed_limit})

from django.utils import timezone
from django.db.models import Max

@require_http_methods(["POST"])
@csrf_exempt
def end_session(request, session_id):
    """End a driving session and calculate final statistics."""
    try:
        # Get the active session
        session = DriverSession.objects.get(id=int(session_id), active=True)
        
        # Mark session as inactive and set end time
        session.active = False
        session.end_time = timezone.now()
        
        # Calculate distance if not already calculated
        if not session.total_distance:
            locations = session.locations.order_by('timestamp')
            total_distance = 0
            if len(locations) > 1:
                for i in range(1, len(locations)):
                    prev_loc = locations[i-1]
                    curr_loc = locations[i]
                    distance = haversine_distance(
                        prev_loc.latitude, prev_loc.longitude,
                        curr_loc.latitude, curr_loc.longitude
                    )
                    total_distance += distance
            session.total_distance = total_distance / 1000  # Convert to km
        
        # Calculate max speed if not already calculated
        if not session.max_speed:
            max_speed = session.locations.aggregate(max_speed=Max('speed_kmh'))['max_speed'] or 0
            session.max_speed = max_speed
        
        # Save the session with all updates
        session.save()
        
        return JsonResponse({
            "status": "session ended", 
            "distance": session.total_distance, 
            "max_speed": session.max_speed,
            "duration": (session.end_time - session.start_time).total_seconds()
        })
        
    except (ValueError, DriverSession.DoesNotExist):
        return JsonResponse({"error": "Session not found"}, status=404)