from datetime import timedelta, timezone

from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import RouteRequestSerializer
from .services import geo, mapbox, recommend, risk, weather


def build_routes(data):
    """Geocode, fetch routes, add checkpoints. Each checkpoint's 'eta' is a datetime (UTC)."""
    departure = data["departure_time"].astimezone(timezone.utc)
    origin = mapbox.geocode(data["origin"])
    destination = mapbox.geocode(data["destination"])

    routes = []
    for i, rt in enumerate(mapbox.get_routes(origin, destination)):
        interval = data.get("interval_miles") or geo.choose_interval_miles(rt["distance_miles"])
        points = geo.sample_checkpoints(
            rt["coordinates"], interval, rt["segment_seconds"], rt["duration_seconds"]
        )
        for p in points:
            p["eta"] = departure + timedelta(seconds=p.pop("offset_seconds"))
        routes.append(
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
    return origin, destination, routes


def etas_to_text(routes):
    for r in routes:
        for cp in r["checkpoints"]:
            cp["eta"] = cp["eta"].isoformat()


class RoutesView(APIView):
    """POST /api/routes/ : routes + checkpoints + ETAs only (handy for debugging)."""

    def post(self, request):
        ser = RouteRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            origin, destination, routes = build_routes(ser.validated_data)
        except mapbox.MapboxError as exc:
            return Response({"error": str(exc)}, status=400)
        etas_to_text(routes)
        return Response({"origin": origin, "destination": destination, "routes": routes})


class AnalyzeView(APIView):
    """POST /api/analyze/ : the full pipeline, routes -> weather -> risk -> recommendation."""

    def post(self, request):
        ser = RouteRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        load = data["load_weight_lb"]

        try:
            origin, destination, routes = build_routes(data)
            weather.attach_weather([cp for r in routes for cp in r["checkpoints"]])
        except mapbox.MapboxError as exc:
            return Response({"error": str(exc)}, status=400)
        except weather.WeatherError as exc:
            return Response({"error": str(exc)}, status=502)

        for r in routes:
            levels = []
            for cp in r["checkpoints"]:
                cp["risk"] = risk.classify_checkpoint(cp["weather"], load)
                levels.append(cp["risk"]["level"])
            owned = risk.miles_owned(r["checkpoints"])
            r["risk_summary"] = risk.summarize_route(levels, owned, r["duration_seconds"])

        ranked = recommend.rank_routes(routes)
        for rank, r in enumerate(ranked, start=1):
            r["rank"] = rank
            r["recommended"] = rank == 1

        warning = None
        if ranked[0]["risk_summary"]["no_travel_miles"] > 0:
            warning = "Every route has stretches rated No Travel. Consider a different departure time."

        etas_to_text(routes)
        return Response(
            {
                "origin": origin,
                "destination": destination,
                "recommended_route_id": ranked[0]["id"],
                "recommendation_reason": recommend.explain(ranked),
                "warning": warning,
                "routes": routes,  # original order; each route carries its own rank
            }
        )
