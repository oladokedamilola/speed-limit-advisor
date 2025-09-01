from .models import LocationRecord, DrivingAlert

TOLERANCE_BUFFER = 5  # km/h

def evaluate_advisory(location_record: LocationRecord, speed_limit: float) -> dict:
    """
    Determines if the driver is overspeeding and stores an alert.
    Returns advisory data.
    """
    driver_speed = location_record.speed_kmh or 0
    alert_triggered = driver_speed > (speed_limit + TOLERANCE_BUFFER)

    # Store alert
    alert = DrivingAlert.objects.create(
        location=location_record,
        speed_limit=speed_limit,
        alert_triggered=alert_triggered,
        buffer_kmh=TOLERANCE_BUFFER
    )

    # Update session total alerts
    session = location_record.driver_session
    if alert_triggered:
        session.total_alerts += 1
        session.save(update_fields=["total_alerts"])

    # Return data for frontend or WebSocket push
    return {
        "current_speed": driver_speed,
        "speed_limit": speed_limit,
        "is_overspeed": alert_triggered,
        "road_name": getattr(location_record, "road_name", ""),
        "buffer": TOLERANCE_BUFFER
    }
