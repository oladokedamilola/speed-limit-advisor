import datetime
import math
import requests
from typing import Optional, Tuple
from django.utils import timezone

from .models import RoadSegment, SpeedLimitRecord

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Default speed rules (prototype)
DEFAULT_SPEED_RULES = {
    "urban": 50,   # km/h
    "rural": 80,   # km/h
    "motorway": 120,
}


def _build_overpass_query(lat: float, lon: float, radius_m: int = 40) -> str:
    """Find closest road (way) with a maxspeed tag around the point"""
    return f"""
    [out:json][timeout:10];
    way(around:{radius_m},{lat},{lon})[highway][maxspeed];
    out tags ids center 1;
    """


def _parse_maxspeed(tag_value: str) -> Optional[int]:
    """Convert OSM maxspeed strings to integer km/h"""
    if not tag_value:
        return None
    v = tag_value.lower().strip()
    if v in {"signals", "variable"}:
        return None
    if v == "none":
        return None
    if "mph" in v:
        try:
            mph = float(v.replace("mph", "").strip())
            return int(round(mph * 1.60934))
        except ValueError:
            return None
    for suffix in ["km/h", "kph"]:
        if suffix in v:
            v = v.replace(suffix, "").strip()
            break
    try:
        return int(round(float(v)))
    except ValueError:
        return None


def _haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def get_default_speed(lat: float, lon: float) -> Tuple[int, dict]:
    """Return fallback speed limit and metadata if OSM fails"""
    # Simple prototype: define urban area roughly around central London
    if 51.30 < lat < 51.60 and -0.3 < lon < 0.3:
        limit = DEFAULT_SPEED_RULES["urban"]
        road_type = "urban"
    else:
        limit = DEFAULT_SPEED_RULES["rural"]
        road_type = "rural"

    meta = {
        "source": "DEFAULT_RULE",
        "road_name": "",
        "way_id": None,
        "cached": False,
        "road_type": road_type
    }
    return limit, meta


def get_speed_limit_for_point(lat: float, lon: float) -> Tuple[Optional[int], dict]:
    """
    Returns (speed_limit_kmh, metadata)
    Checks cache → OSM → fallback default
    """
    # 1. Check recent cached record (~50m, last 12h)
    twelve_hours_ago = timezone.now() - datetime.timedelta(hours=12)  # ✅ timezone-aware
    cached = (
        SpeedLimitRecord.objects
        .filter(retrieved_at__gte=twelve_hours_ago)
        .order_by("-retrieved_at")[:200]
    )
    for rec in cached:
        if _haversine_km(lat, lon, rec.lat, rec.lon) <= 0.05:  # ~50m
            return rec.limit_value, {
                "source": rec.source,
                "way_id": rec.way_id,
                "road_name": rec.road_name,
                "cached": True,
                "road_type": getattr(rec, "road_type", None)
            }

    # 2. Query Overpass API
    q = _build_overpass_query(lat, lon)
    try:
        resp = requests.post(OVERPASS_URL, data={"data": q}, timeout=12)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        # If network error, fallback
        return get_default_speed(lat, lon)

    best_limit = None
    best_way = None
    best_name = None
    road_type = "unknown"

    for el in data.get("elements", []):
        tags = el.get("tags", {})
        maxspeed = _parse_maxspeed(tags.get("maxspeed"))
        if maxspeed:
            best_limit = maxspeed
            best_way = el.get("id")
            best_name = tags.get("name", "")
            road_type = tags.get("highway", "unknown")
            break  # first matched road

    if best_limit is not None:
        seg, _ = RoadSegment.objects.get_or_create(
            way_id=best_way,
            defaults={"name": best_name or ""}
        )
        rec = SpeedLimitRecord.objects.create(
            road_segment=seg,
            road_name=best_name or "",
            way_id=best_way,
            lat=lat,
            lon=lon,
            limit_value=best_limit,
            source="OSM_MAXSPEED",
            retrieved_at=timezone.now(),  # ✅ always store tz-aware datetime
        )
        return best_limit, {
            "source": rec.source,
            "way_id": best_way,
            "road_name": best_name,
            "cached": False,
            "road_type": road_type
        }

    # 3. Fallback if no OSM data
    return get_default_speed(lat, lon)
