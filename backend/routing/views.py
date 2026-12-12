from datetime import timedelta, timezone

from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import geo, mapbox


class RoutesView(APIView):
    """POST /api/routes/ : routes + checkpoints with ETAs (weather/risk added in step 2)."""

    def post(self, request):
        ser = RouteRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        departure = data["departure_time"].astimezone(timezone.utc)  # work in UTC

        try:
            origin = mapbox.geocode(data["origin"])
            destination = mapbox.geocode(data["destination"])
            routes = mapbox.get_routes(origin, destination)
        except mapbox.MapboxError as exc:
            return Response({"error": str(exc)}, status=400)

        out = []
        for i, rt in enumerate(routes):
            interval = data.get("interval_miles") or geo.choose_interval_miles(
                rt["distance_miles"]
            )
            points = geo.sample_checkpoints(
                rt["coordinates"], interval, rt["segment_seconds"], rt["duration_seconds"]
            )
            for p in points:
                p["eta"] = (departure + timedelta(seconds=p.pop("offset_seconds"))).isoformat()
            out.append(
                {
                    "id": i,
                    "summary": rt["summary"],
                    "distance_miles": round(rt["distance_miles"], 1),
                    "duration_seconds": round(rt["duration_seconds"]),
                    "interval_miles": interval,
                    "geometry": rt["coordinates"],
                    "checkpoints": points,
                }
            )
        return Response({"origin": origin, "destination": destination, "routes": out})
