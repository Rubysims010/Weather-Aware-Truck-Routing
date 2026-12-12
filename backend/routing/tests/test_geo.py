import pytest

from routing.services.geo import (
    choose_interval_miles,
    haversine_miles,
    sample_checkpoints,
)

# A straight line due north, ~69 miles per degree of latitude.
LINE = [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)]


def test_haversine_one_degree_latitude():
    assert haversine_miles((0, 0), (0, 1)) == pytest.approx(69.1, abs=0.3)


@pytest.mark.parametrize("miles,expected", [(40, 10), (149.9, 10), (150, 25), (500, 25), (501, 50)])
def test_interval_choice(miles, expected):
    assert choose_interval_miles(miles) == expected


def test_checkpoints_spacing_start_and_end():
    cps = sample_checkpoints(LINE, 25, total_seconds=7200)
    assert cps[0]["mile"] == 0 and cps[0]["offset_seconds"] == 0
    assert cps[-1]["mile"] == pytest.approx(138.2, abs=0.6)  # destination always included
    assert [c["mile"] for c in cps[:4]] == [0, 25, 50, 75]


def test_eta_offsets_increase_and_match_total():
    cps = sample_checkpoints(LINE, 25, total_seconds=7200)
    offsets = [c["offset_seconds"] for c in cps]
    assert offsets == sorted(offsets)
    assert offsets[-1] == pytest.approx(7200, abs=1)


def test_uses_segment_durations_when_available():
    # leg 1 (~69 mi) takes 1h, leg 2 (~69 mi) takes 3h: the slow leg must show up in ETAs
    cps = {c["mile"]: c["offset_seconds"] for c in sample_checkpoints(LINE, 25, segment_seconds=[3600, 10800])}
    assert cps[50] == pytest.approx(50 / 69.09 * 3600, abs=30)                 # inside leg 1
    assert cps[75] == pytest.approx(3600 + (75 - 69.09) / 69.09 * 10800, abs=30)  # inside leg 2


def test_interpolated_point_lies_on_the_line():
    cps = sample_checkpoints(LINE, 25, total_seconds=7200)
    assert all(c["lon"] == pytest.approx(0.0) for c in cps)
    assert cps[1]["lat"] == pytest.approx(25 / 69.1, abs=0.01)
