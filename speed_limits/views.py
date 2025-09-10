# speed_limit/views.py
import requests
from django.http import JsonResponse
from django.utils.timezone import now
from .models import RoadSegment, SpeedLimitRecord

def get_speed_limit(request):
    try:
        lat = float(request.GET.get("lat"))
        lon = float(request.GET.get("lon"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid or missing coordinates"}, status=400)

    # 1. Try cache lookup (within ~100m)
    nearby = SpeedLimitRecord.objects.filter(
        lat__range=(lat - 0.001, lat + 0.001),
        lon__range=(lon - 0.001, lon + 0.001),
    ).order_by("-retrieved_at").first()
    if nearby:
        return JsonResponse({
            "speed_limit": nearby.limit_value,
            "source": nearby.source,
            "road_name": nearby.road_name,
            "way_id": nearby.way_id,
            "cached": True,
        })

    # 2. Query Overpass for nearest road with maxspeed
    url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    way(around:100,{lat},{lon})["highway"];
    out tags geom 1;
    """
    r = requests.get(url, params={"data": query}, timeout=15)
    r.raise_for_status()
    data = r.json()

    limit_value = None
    way_id = None
    road_name = None

    if data.get("elements"):
        way = data["elements"][0]
        way_id = way["id"]
        tags = way.get("tags", {})
        road_name = tags.get("name", "")
        maxspeed = tags.get("maxspeed")

        if maxspeed:
            try:
                limit_value = int(maxspeed.split()[0])  # e.g. "50 km/h"
            except Exception:
                pass

    if not limit_value:
        # fallback: country default (can be smarter)
        limit_value = 50

    # 3. Ensure RoadSegment exists
    road_segment = None
    if way_id:
        road_segment, _ = RoadSegment.objects.get_or_create(
            way_id=way_id,
            defaults={"name": road_name or "", "default_speed_limit": limit_value},
        )

    # 4. Save SpeedLimitRecord
    record = SpeedLimitRecord.objects.create(
        road_segment=road_segment,
        road_name=road_name or "",
        way_id=way_id,
        lat=lat,
        lon=lon,
        limit_value=limit_value,
        source="OSM_MAXSPEED" if way_id else "DEFAULT_RULE",
    )

    return JsonResponse({
        "speed_limit": record.limit_value,
        "source": record.source,
        "road_name": record.road_name,
        "way_id": record.way_id,
        "cached": False,
    })
