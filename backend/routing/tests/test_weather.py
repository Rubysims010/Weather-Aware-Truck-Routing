from datetime import datetime, timedelta, timezone

import pytest

from routing.services import weather

UTC = timezone.utc


def test_hour_key_rounds_to_nearest_hour():
    assert weather.hour_key(datetime(2026, 12, 11, 6, 29, tzinfo=UTC)) == "2026-12-11T06:00"
    assert weather.hour_key(datetime(2026, 12, 11, 6, 30, tzinfo=UTC)) == "2026-12-11T07:00"


def test_hour_key_rolls_over_midnight():
    assert weather.hour_key(datetime(2026, 12, 11, 23, 40, tzinfo=UTC)) == "2026-12-12T00:00"


def test_hour_key_converts_to_utc_first():
    ist = timezone(timedelta(hours=5, minutes=30))
    assert weather.hour_key(datetime(2026, 12, 11, 11, 30, tzinfo=ist)) == "2026-12-11T06:00"


def test_parse_location_sums_rain_and_showers_and_treats_none_as_zero():
    loc = {"hourly": {
        "time": ["2026-12-11T06:00", "2026-12-11T07:00"],
        "wind_speed_10m": [12.5, None], "wind_gusts_10m": [20.0, None],
        "rain": [0.05, None], "showers": [0.10, 0.2], "snowfall": [0.0, None],
    }}
    out = weather.parse_location(loc)
    assert out["2026-12-11T06:00"]["rain_in_hr"] == pytest.approx(0.15)
    assert out["2026-12-11T06:00"]["wind_mph"] == 12.5
    assert out["2026-12-11T07:00"] == {"wind_mph": 0, "gust_mph": 0, "rain_in_hr": 0.2, "snow_in_hr": 0}


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload, self.status_code = payload, status

    def json(self):
        return self._payload


LOC = {"hourly": {"time": ["2026-12-11T06:00"], "wind_speed_10m": [9], "wind_gusts_10m": [15],
                  "rain": [0], "showers": [0], "snowfall": [0]}}


def test_fetch_batch_handles_single_location_object(monkeypatch):
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: FakeResponse(LOC))
    result = weather._fetch_batch([(41.88, -87.63)], "2026-12-11", "2026-12-11")
    assert len(result) == 1 and result[0]["2026-12-11T06:00"]["wind_mph"] == 9


def test_fetch_batch_handles_list_of_locations(monkeypatch):
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: FakeResponse([LOC, LOC]))
    assert len(weather._fetch_batch([(1, 1), (2, 2)], "2026-12-11", "2026-12-11")) == 2


def test_fetch_batch_errors(monkeypatch):
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: FakeResponse({}, status=500))
    with pytest.raises(weather.WeatherError):
        weather._fetch_batch([(1, 1)], "2026-12-11", "2026-12-11")
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: FakeResponse([LOC]))
    with pytest.raises(weather.WeatherError):  # asked for 2 places, got 1 back
        weather._fetch_batch([(1, 1), (2, 2)], "2026-12-11", "2026-12-11")


HOURS = {
    "2026-12-11T06:00": {"wind_mph": 10, "gust_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0},
    "2026-12-11T07:00": {"wind_mph": 40, "gust_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0},
}


def two_checkpoints():
    return [
        {"lat": 41.8801, "lon": -87.6301, "eta": datetime(2026, 12, 11, 6, 20, tzinfo=UTC)},
        {"lat": 41.8799, "lon": -87.6299, "eta": datetime(2026, 12, 11, 6, 40, tzinfo=UTC)},
    ]


def test_attach_weather_uses_the_hour_of_each_eta_and_dedupes_and_caches(monkeypatch):
    calls = []

    def fake_fetch(points, start, end):
        calls.append(list(points))
        return [HOURS for _ in points]

    monkeypatch.setattr(weather, "_fetch_batch", fake_fetch)
    cps = two_checkpoints()
    weather.attach_weather(cps)
    assert cps[0]["weather"]["wind_mph"] == 10   # 06:20 -> 06:00 hour
    assert cps[1]["weather"]["wind_mph"] == 40   # 06:40 -> 07:00 hour
    assert len(calls) == 1 and len(calls[0]) == 1  # both round to the same place: 1 request, 1 point

    weather.attach_weather(two_checkpoints())    # same trip again: served from the cache
    assert len(calls) == 1


def test_attach_weather_splits_big_jobs_into_batches(monkeypatch):
    sizes = []

    def fake_fetch(points, start, end):
        sizes.append(len(points))
        return [HOURS for _ in points]

    monkeypatch.setattr(weather, "_fetch_batch", fake_fetch)
    eta = datetime(2026, 12, 11, 6, 0, tzinfo=UTC)
    cps = [{"lat": 30 + i * 0.1, "lon": -90.0, "eta": eta} for i in range(120)]
    weather.attach_weather(cps)
    assert sizes == [50, 50, 20]


def test_missing_hour_raises_a_clear_error(monkeypatch):
    monkeypatch.setattr(weather, "_fetch_batch", lambda pts, s, e: [HOURS for _ in pts])
    cps = [{"lat": 1.0, "lon": 1.0, "eta": datetime(2026, 12, 11, 9, 0, tzinfo=UTC)}]
    with pytest.raises(weather.WeatherError):
        weather.attach_weather(cps)
