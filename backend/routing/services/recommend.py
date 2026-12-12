"""Pick the best route. The order of CRITERIA is the order of the brief."""

# (key in risk_summary, wording for the explanation). No Travel is my addition as rule 0:
# a route you must not drive should never beat one you can.
CRITERIA = [
    ("no_travel_miles", "fewest No Travel miles"),
    ("severe_miles", "fewest Severe miles"),
    ("high_miles", "fewest High miles"),
    ("avg_risk", "lowest average risk"),
    ("duration_seconds", "shortest travel time"),
]


def rank_routes(routes):
    """Best first. Compares criterion 1, and only looks at criterion 2 if they tie, etc."""
    return sorted(routes, key=lambda r: tuple(r["risk_summary"][k] for k, _ in CRITERIA))


def _fmt(key, value):
    if key == "duration_seconds":
        hours, minutes = divmod(round(value / 60), 60)
        return f"{hours}h {minutes:02d}m"
    if key == "avg_risk":
        return f"{value:.2f}"
    return f"{value:.1f} mi"


def explain(ranked):
    """One sentence on which rule decided it, comparing winner and runner-up."""
    if len(ranked) < 2:
        return "Only one route was available."
    best, second = ranked[0]["risk_summary"], ranked[1]["risk_summary"]
    for key, label in CRITERIA:
        if best[key] != second[key]:
            return (
                f"Recommended for {label}: {_fmt(key, best[key])} "
                f"vs {_fmt(key, second[key])} on the next-best route."
            )
    return "The routes are tied on every rule."
