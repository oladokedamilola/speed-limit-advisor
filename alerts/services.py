from typing import Optional, Tuple
from location.models import DriverSession, LocationRecord
from speed_limits.services import get_speed_limit_for_point

SPEED_TOLERANCE_KMH = 5  # buffer to reduce false positives

def get_latest_location(session_id: int) -> Optional[LocationRecord]:
    try:
        session = DriverSession.objects.get(pk=session_id)
    except DriverSession.DoesNotExist:
        return None
    return session.locations.order_by("-timestamp").first()

def compute_advisory(session_id: int):
    latest = get_latest_location(session_id)
    if not latest:
        return None, {"error": "No location for session"}

    limit, meta = get_speed_limit_for_point(latest.latitude, latest.longitude)
    current_speed = latest.speed_kmh or 0.0

    if limit is None:
        return {
            "current_speed": current_speed,
            "speed_limit": None,
            "is_overspeed": False,
            "alert_type": "none",
            "note": "Speed limit not found",
        }, meta

    is_overspeed = current_speed > (limit + SPEED_TOLERANCE_KMH)
    alert_type = "visual+audio" if is_overspeed else "none"

    return {
        "current_speed": round(current_speed, 1),
        "speed_limit": int(limit),
        "is_overspeed": is_overspeed,
        "alert_type": alert_type,
    }, meta
