from routing.services.recommend import explain, rank_routes


def route(i, nt=0, sev=0, high=0, avg=0.0, dur=3600):
    return {"id": i, "risk_summary": {
        "no_travel_miles": nt, "severe_miles": sev, "high_miles": high,
        "avg_risk": avg, "duration_seconds": dur}}


def ids(routes):
    return [r["id"] for r in rank_routes(routes)]


def test_fewest_severe_miles_beats_a_faster_route():
    assert ids([route(0, sev=10, dur=3000), route(1, sev=0, dur=9000)]) == [1, 0]


def test_high_miles_only_matter_when_severe_ties():
    assert ids([route(0, sev=5, high=0), route(1, sev=2, high=50)]) == [1, 0]
    assert ids([route(0, sev=5, high=30), route(1, sev=5, high=10)]) == [1, 0]


def test_average_risk_breaks_a_tie_on_severe_and_high():
    assert ids([route(0, avg=1.4), route(1, avg=0.6)]) == [1, 0]


def test_time_is_the_last_tiebreaker():
    assert ids([route(0, dur=5000), route(1, dur=4000)]) == [1, 0]


def test_no_travel_miles_beat_everything():
    assert ids([route(0, nt=3, sev=0), route(1, nt=0, sev=40)]) == [1, 0]


def test_stable_when_fully_tied():
    assert ids([route(0), route(1), route(2)]) == [0, 1, 2]


def test_explain_names_the_deciding_rule():
    ranked = rank_routes([route(0, sev=14.2, dur=3000), route(1, sev=0, dur=6000)])
    text = explain(ranked)
    assert "fewest Severe miles" in text and "0.0 mi" in text and "14.2 mi" in text


def test_explain_falls_through_to_time():
    ranked = rank_routes([route(0, dur=7200), route(1, dur=3600)])
    text = explain(ranked)
    assert "shortest travel time" in text and "1h 00m" in text and "2h 00m" in text


def test_explain_single_route():
    assert explain([route(0)]) == "Only one route was available."
