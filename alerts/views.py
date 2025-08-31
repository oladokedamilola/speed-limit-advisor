from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .services import compute_advisory

@api_view(["GET"])
def advisory_view(request):
    try:
        session_id = int(request.query_params.get("session_id"))
    except (TypeError, ValueError):
        return Response({"detail": "session_id is required as integer"}, status=status.HTTP_400_BAD_REQUEST)

    payload, meta = compute_advisory(session_id)
    if payload is None:
        return Response({"detail": meta.get("error", "Unknown error")}, status=status.HTTP_400_BAD_REQUEST)

    payload.update({
        "source": meta.get("source"),
        "road_name": meta.get("road_name", ""),
        "way_id": meta.get("way_id"),
        "cached": meta.get("cached", False),
    })
    return Response(payload)
