"""Thin wrapper around the Mapbox Geocoding and Directions APIs."""
import requests
from django.conf import settings

METERS_PER_MILE = 1609.344
TIMEOUT = 15


class MapboxError(Exception):
    pass


def geocode(query):
    """Place name -> (lon, lat)."""
    url = "https://api.mapbox.com/search/geocode/v6/forward"
    r = requests.get(
        url,
        params={"q": query, "limit": 1, "access_token": settings.MAPBOX_TOKEN},
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise MapboxError(f"Geocoding failed ({r.status_code})")
    features = r.json().get("features", [])
    if not features:
        raise MapboxError(f"Could not find a place called '{query}'")
    lon, lat = features[0]["geometry"]["coordinates"]
    return lon, lat


def get_routes(origin, destination):
    """Up to 3 driving routes (fastest + alternatives) between two (lon, lat) points."""
    coords = f"{origin[0]},{origin[1]};{destination[0]},{destination[1]}"
    url = f"https://api.mapbox.com/directions/v5/mapbox/driving/{coords}"
    r = requests.get(
        url,
        params={
            "alternatives": "true",
            "geometries": "geojson",
            "overview": "full",
            "annotations": "duration",
            "access_token": settings.MAPBOX_TOKEN,
        },
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise MapboxError(f"Routing failed ({r.status_code})")

    routes = []
    for rt in r.json().get("routes", [])[:3]:
        leg = rt["legs"][0]
        routes.append(
            {
                "coordinates": rt["geometry"]["coordinates"],
                "distance_miles": rt["distance"] / METERS_PER_MILE,
                "duration_seconds": rt["duration"],
                "segment_seconds": (leg.get("annotation") or {}).get("duration"),
                "summary": leg.get("summary", ""),
            }
        )
    if not routes:
        raise MapboxError("No route found between those places")
    return routes
