"""Weather lookups from Open-Meteo (free, no API key).

Flow: for every checkpoint we know where it is (lat/lon) and when the truck
gets there (eta). We ask Open-Meteo for the hourly forecast at those places in
as few requests as possible, then pick the hour closest to each ETA.
"""
from datetime import timedelta, timezone

import requests
from django.core.cache import cache

URL = "https://api.open-meteo.com/v1/forecast"
HOURLY = "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall"
BATCH_SIZE = 50          # locations per request (keeps the URL short)
CACHE_SECONDS = 30 * 60  # forecasts update about hourly, 30 min is plenty
TIMEOUT = 20


class WeatherError(Exception):
    pass


def round_coord(value):
    """2 decimals is about 1 km, so nearby checkpoints share one cached forecast."""
    return round(value, 2)


def hour_key(dt):
    """ETA -> nearest whole hour, written the way Open-Meteo writes it (UTC)."""
    dt = dt.astimezone(timezone.utc)
    rounded = (dt + timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)
    return rounded.strftime("%Y-%m-%dT%H:00")


def parse_location(loc):
    """One location's JSON -> {hour string: weather values in mph and inches/hour}."""
    h = loc["hourly"]
    out = {}
    for i, t in enumerate(h["time"]):
        out[t] = {
            "wind_mph": h["wind_speed_10m"][i] or 0,
            "gust_mph": h["wind_gusts_10m"][i] or 0,
            "rain_in_hr": (h["rain"][i] or 0) + (h["showers"][i] or 0),
            "snow_in_hr": h["snowfall"][i] or 0,
        }
    return out


def _fetch_batch(points, start, end):
    """points: list of (lat, lon). One HTTP request, one parsed forecast per point."""
    r = requests.get(
        URL,
        params={
            "latitude": ",".join(str(p[0]) for p in points),
            "longitude": ",".join(str(p[1]) for p in points),
            "hourly": HOURLY,
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "start_date": start,
            "end_date": end,
        },
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise WeatherError(f"Weather service error ({r.status_code})")
    data = r.json()
    if isinstance(data, dict):  # a single location comes back as an object, not a list
        data = [data]
    if len(data) != len(points):
        raise WeatherError("Weather service returned an unexpected response")
    return [parse_location(d) for d in data]


def _cache_key(point, start, end):
    return f"wx:{point[0]}:{point[1]}:{start}:{end}"


def attach_weather(checkpoints):
    """Add cp['weather'] to every checkpoint.

    Each checkpoint needs 'lat', 'lon' and 'eta' (a timezone-aware datetime).
    """
    keys = [hour_key(cp["eta"]) for cp in checkpoints]
    start, end = min(keys)[:10], max(keys)[:10]  # 'YYYY-MM-DD' part of the hour strings
    points = sorted({(round_coord(cp["lat"]), round_coord(cp["lon"])) for cp in checkpoints})

    forecasts, missing = {}, []
    for pt in points:
        hit = cache.get(_cache_key(pt, start, end))
        if hit is None:
            missing.append(pt)
        else:
            forecasts[pt] = hit

    for i in range(0, len(missing), BATCH_SIZE):
        chunk = missing[i : i + BATCH_SIZE]
        for pt, forecast in zip(chunk, _fetch_batch(chunk, start, end)):
            forecasts[pt] = forecast
            cache.set(_cache_key(pt, start, end), forecast, CACHE_SECONDS)

    for cp, key in zip(checkpoints, keys):
        pt = (round_coord(cp["lat"]), round_coord(cp["lon"]))
        try:
            cp["weather"] = forecasts[pt][key]
        except KeyError:
            raise WeatherError(
                f"No forecast available for {key} UTC. Try an earlier departure."
            )
