from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from routing.serializers import RouteRequestSerializer
from routing.services import mapbox, weather


def departure(days=1, hour=6):
    return (timezone.now() + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)


def payload(dep, load=20_000):
    return {"origin": "A", "destination": "B", "departure_time": dep.isoformat(),
            "load_weight_lb": load, "interval_miles": 25}


def test_serializer_window():
    ok = RouteRequestSerializer(data=payload(departure(1)))
    too_far = RouteRequestSerializer(data=payload(departure(15)))
    past = RouteRequestSerializer(data=payload(departure(-2)))
    assert ok.is_valid() and not too_far.is_valid() and not past.is_valid()


def test_serializer_rejects_bad_weight():
    bad = payload(departure(1), load=-5)
    assert not RouteRequestSerializer(data=bad).is_valid()


def fake_route(lon, duration):
    return {
        "coordinates": [(lon, 41.8), (lon, 42.4), (lon, 43.0)],   # ~83 miles due north
        "distance_miles": 83.0, "duration_seconds": duration,
        "segment_seconds": [duration / 2, duration / 2], "summary": f"Road at {lon}",
    }


@pytest.fixture
def stub_world(monkeypatch):
    """Two routes: route 0 is faster but runs through 50 mph wind, route 1 is calm."""
    dep = departure(1)
    day = dep.strftime("%Y-%m-%d")
    monkeypatch.setattr(mapbox, "geocode", lambda q: (-87.6, 41.8))
    monkeypatch.setattr(mapbox, "get_routes", lambda o, d: [fake_route(-87.6, 4800), fake_route(-87.0, 5400)])

    def fake_fetch(points, start, end):
        out = []
        for lat, lon in points:
            wind = 50 if lon == -87.6 else 5
            out.append({f"{day}T{h:02d}:00": {"wind_mph": wind, "gust_mph": wind + 8,
                                              "rain_in_hr": 0, "snow_in_hr": 0} for h in range(24)})
        return out

    monkeypatch.setattr(weather, "_fetch_batch", fake_fetch)
    return dep


def test_calm_route_wins_over_faster_windy_route(stub_world):
    res = APIClient().post("/api/analyze/", payload(stub_world), format="json")
    assert res.status_code == 200
    body = res.json()
    assert body["recommended_route_id"] == 1
    r0, r1 = body["routes"]
    assert r0["risk_summary"]["severe_miles"] > 70 and r1["risk_summary"]["severe_miles"] == 0
    assert r0["rank"] == 2 and r1["rank"] == 1 and r1["recommended"] is True
    cp = r0["checkpoints"][1]
    assert cp["weather"]["wind_mph"] == 50 and cp["risk"]["label"] == "Severe"
    assert cp["eta"].endswith("+00:00")
    assert "fewest Severe miles" in body["recommendation_reason"]
    assert body["warning"] is None


def test_heavy_load_turns_the_same_wind_into_no_travel(stub_world):
    res = APIClient().post("/api/analyze/", payload(stub_world, load=35_000), format="json")
    body = res.json()
    assert body["routes"][0]["risk_summary"]["no_travel_miles"] > 70
    assert body["recommended_route_id"] == 1


def test_weather_outage_returns_502(monkeypatch, stub_world):
    def boom(points, start, end):
        raise weather.WeatherError("down")
    monkeypatch.setattr(weather, "_fetch_batch", boom)
    res = APIClient().post("/api/analyze/", payload(stub_world), format="json")
    assert res.status_code == 502


def test_unknown_place_returns_400(monkeypatch):
    def nope(q):
        raise mapbox.MapboxError("Could not find a place called 'A'")
    monkeypatch.setattr(mapbox, "geocode", nope)
    res = APIClient().post("/api/analyze/", payload(departure(1)), format="json")
    assert res.status_code == 400 and "Could not find" in res.json()["error"]
