"""Risk rules from the brief. Pure functions, no network.

Levels: 0 Low, 1 Moderate, 2 High, 3 Severe, 4 No Travel.
"""
LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_NAMES = ["Low", "Moderate", "High", "Severe", "No Travel"]

# Where Moderate, High, Severe and No Travel start: (bound, inclusive?).
# The brief's ranges touch at their edges (0.25 is in both Moderate and High),
# so my rule is: a value ON a bound belongs to the higher level, EXCEPT where the
# brief writes a strict '>' (rain > 1.00, snow > 3.0), where the bound itself stays Severe.
WIND_STEPS = [(25, True), (35, True), (45, True), (55, True)]
RAIN_STEPS = [(0.10, True), (0.25, True), (0.50, True), (1.00, False)]
SNOW_STEPS = [(0.5, True), (1.0, True), (2.0, True), (3.0, False)]


def _level(value, steps):
    """Count how many bounds the value has reached."""
    return sum(1 for bound, inclusive in steps if (value >= bound if inclusive else value > bound))


def wind_level(mph, load_lb):
    """Wind level, with the load rules applied on top."""
    level = _level(mph, WIND_STEPS)
    if level == SEVERE and load_lb > 30_000:   # 45-54 mph and heavy -> No Travel
        return NO_TRAVEL
    if level == HIGH and load_lb > 40_000:     # 35-44 mph and very heavy -> Severe
        return SEVERE
    return level


def rain_level(inches_per_hr):
    return _level(inches_per_hr, RAIN_STEPS)


def snow_level(inches_per_hr):
    return _level(inches_per_hr, SNOW_STEPS)


def classify_checkpoint(weather, load_lb):
    """Overall level = the worst of wind, rain and snow."""
    by_condition = {
        "wind": wind_level(weather["wind_mph"], load_lb),
        "rain": rain_level(weather["rain_in_hr"]),
        "snow": snow_level(weather["snow_in_hr"]),
    }
    level = max(by_condition.values())
    return {
        "level": level,
        "label": LEVEL_NAMES[level],
        "by_condition": by_condition,
        "main_factor": None if level == LOW else max(by_condition, key=by_condition.get),
    }


def miles_owned(checkpoints):
    """Miles of road each checkpoint is responsible for: halfway to each neighbour."""
    m = [c["mile"] for c in checkpoints]
    n = len(m)
    if n < 2:
        return [0.0] * n
    owned = []
    for i in range(n):
        lo = m[i] if i == 0 else (m[i - 1] + m[i]) / 2
        hi = m[i] if i == n - 1 else (m[i] + m[i + 1]) / 2
        owned.append(hi - lo)
    return owned


def summarize_route(levels, owned, duration_seconds):
    """Roll the checkpoints up into the numbers the ranking uses."""
    miles = [0.0] * 5
    for level, mi in zip(levels, owned):
        miles[level] += mi
    total = sum(owned)
    avg = sum(l * mi for l, mi in zip(levels, owned)) / total if total else 0.0
    worst = max(levels) if levels else LOW
    return {
        "miles_by_level": {LEVEL_NAMES[i]: round(miles[i], 1) for i in range(5)},
        "no_travel_miles": round(miles[NO_TRAVEL], 1),
        "severe_miles": round(miles[SEVERE], 1),
        "high_miles": round(miles[HIGH], 1),
        "avg_risk": round(avg, 2),
        "worst_level": worst,
        "worst_label": LEVEL_NAMES[worst],
        "duration_seconds": duration_seconds,
    }
