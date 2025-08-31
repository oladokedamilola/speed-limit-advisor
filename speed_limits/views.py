from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .services import get_speed_limit_for_point
from .serializers import SpeedLimitResponseSerializer

@api_view(["GET"])
def speed_limit_view(request):
    try:
        lat = float(request.query_params.get("lat"))
        lon = float(request.query_params.get("lon"))
    except (TypeError, ValueError):
        return Response({"detail": "lat and lon are required as floats"}, status=status.HTTP_400_BAD_REQUEST)

    limit, meta = get_speed_limit_for_point(lat, lon)
    payload = {
        "road_name": meta.get("road_name", ""),
        "speed_limit": limit,
        "source": meta.get("source", "UNKNOWN"),
        "cached": bool(meta.get("cached")),
        "way_id": meta.get("way_id"),
    }
    return Response(SpeedLimitResponseSerializer(payload).data)
