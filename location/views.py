from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import json

from .models import DriverSession, LocationRecord
from .serializers import LocationInSerializer, LocationOutSerializer
from speed_limits.services import get_speed_limit_for_point
from .utils import evaluate_advisory

from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


@api_view(["POST"])
def ingest_location(request):
    """
    Receives current GPS location + speed and evaluates advisory.
    Stores LocationRecord and DrivingAlert if overspeed.
    Pushes real-time advisory via WebSocket.
    """
    ser = LocationInSerializer(data=request.data)
    ser.is_valid(raise_exception=True)

    lat = ser.validated_data["lat"]
    lon = ser.validated_data["lon"]
    speed = ser.validated_data.get("speed", 0)
    session_id = ser.validated_data.get("session_id")
    driver_id = ser.validated_data.get("driver_id", "")

    # Create or reuse session
    if session_id:
        try:
            session = DriverSession.objects.get(pk=session_id)
        except DriverSession.DoesNotExist:
            return Response(
                {"detail": "session_id not found"},
                status=status.HTTP_400_BAD_REQUEST
            )
    else:
        session = DriverSession.objects.create(driver_id=driver_id)
        session_id = session.id

    # Save location
    loc = LocationRecord.objects.create(
        driver_session=session,
        latitude=lat,
        longitude=lon,
        speed_kmh=speed,
    )

    # Get speed limit from services.py
    speed_limit, meta = get_speed_limit_for_point(lat, lon)
    loc.road_name = meta.get("road_name", "")
    loc.save(update_fields=["road_name"])

    # Evaluate advisory logic with tolerance buffer
    advisory_data = evaluate_advisory(loc, speed_limit)

    # Push advisory to WebSocket group
    push_advisory(session_id, advisory_data)

    # Return response
    out = {"session_id": session.id, **advisory_data, "accepted": True}
    return Response(LocationOutSerializer(out).data, status=status.HTTP_201_CREATED)


def push_advisory(session_id, advisory_data):
    """
    Sends advisory data to all WebSocket clients for a given session.
    """
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"advisory_{session_id}",
        {
            "type": "send_advisory",
            "data": advisory_data
        }
    )
