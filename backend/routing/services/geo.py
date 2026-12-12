"""Pure geometry helpers: distances, checkpoint sampling, ETAs.

No network calls here, so everything is easy to unit test.
Coordinates are (lon, lat) pairs, the same order Mapbox uses.
"""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_MILES = 3958.8


def haversine_miles(a, b):
    """Great-circle distance in miles between two (lon, lat) points."""
    lon1, lat1, lon2, lat2 = map(radians, (a[0], a[1], b[0], b[1]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(sqrt(h))


def choose_interval_miles(total_miles):
    """Brief says sample every 10 / 25 / 50 miles. Assumption: pick by trip length."""
    if total_miles < 150:
        return 10
    if total_miles <= 500:
        return 25
    return 50


def cumulative(coords, segment_seconds=None, total_seconds=None):
    """Running totals along the polyline.

    Returns (miles, seconds): two lists, one entry per coordinate.
    If per-segment durations are not usable, time is spread in proportion to distance.
    """
    miles = [0.0]
    for i in range(1, len(coords)):
        miles.append(miles[-1] + haversine_miles(coords[i - 1], coords[i]))

    if segment_seconds and len(segment_seconds) == len(coords) - 1:
        seconds = [0.0]
        for s in segment_seconds:
            seconds.append(seconds[-1] + s)
    else:
        total_seconds = total_seconds or 0.0
        total_miles = miles[-1] or 1.0
        seconds = [total_seconds * m / total_miles for m in miles]
    return miles, seconds


def sample_checkpoints(coords, interval_miles, segment_seconds=None, total_seconds=None):
    """Place a checkpoint every `interval_miles` (plus start and end).

    Each checkpoint: {lon, lat, mile, offset_seconds}. offset_seconds is the time
    since departure, so ETA = departure_time + offset_seconds.
    """
    miles, seconds = cumulative(coords, segment_seconds, total_seconds)
    total = miles[-1]

    targets = []
    m = 0.0
    while m < total:
        targets.append(m)
        m += interval_miles
    targets.append(total)  # always include the destination

    checkpoints = []
    seg = 0
    for t in targets:
        # advance to the segment that contains mile t
        while seg < len(coords) - 2 and miles[seg + 1] < t:
            seg += 1
        span = miles[seg + 1] - miles[seg]
        f = 0.0 if span == 0 else min(max((t - miles[seg]) / span, 0.0), 1.0)
        lon = coords[seg][0] + f * (coords[seg + 1][0] - coords[seg][0])
        lat = coords[seg][1] + f * (coords[seg + 1][1] - coords[seg][1])
        offset = seconds[seg] + f * (seconds[seg + 1] - seconds[seg])
        checkpoints.append(
            {"lon": lon, "lat": lat, "mile": round(t, 2), "offset_seconds": offset}
        )
    return checkpoints
