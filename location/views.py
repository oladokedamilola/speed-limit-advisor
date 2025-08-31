from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import DriverSession, LocationRecord
from .serializers import LocationInSerializer, LocationOutSerializer

@api_view(["POST"])
def ingest_location(request):
    ser = LocationInSerializer(data=request.data)
    ser.is_valid(raise_exception=True)
    lat = ser.validated_data["lat"]
    lon = ser.validated_data["lon"]
    speed = ser.validated_data.get("speed")
    session_id = ser.validated_data.get("session_id")
    driver_id = ser.validated_data.get("driver_id", "")

    # Create or reuse session
    if session_id:
        try:
            session = DriverSession.objects.get(pk=session_id)
        except DriverSession.DoesNotExist:
            return Response({"detail": "session_id not found"}, status=status.HTTP_400_BAD_REQUEST)
    else:
        session = DriverSession.objects.create(driver_id=driver_id)

    LocationRecord.objects.create(
        driver_session=session,
        latitude=lat,
        longitude=lon,
        speed_kmh=speed,
    )
    out = {"session_id": session.id, "accepted": True}
    return Response(LocationOutSerializer(out).data, status=status.HTTP_201_CREATED)


from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

def push_advisory(session_id, advisory_data):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"advisory_{session_id}",
        {
            "type": "send_advisory",
            "data": advisory_data
        }
    )
