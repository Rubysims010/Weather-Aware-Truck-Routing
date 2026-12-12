import pytest

from routing.services.risk import (
    HIGH, LOW, MODERATE, NO_TRAVEL, SEVERE,
    classify_checkpoint, miles_owned, rain_level, snow_level, summarize_route, wind_level,
)

LIGHT = 10_000


@pytest.mark.parametrize("mph,expected", [
    (0, LOW), (24.9, LOW), (25, MODERATE), (34.9, MODERATE), (35, HIGH),
    (44.9, HIGH), (45, SEVERE), (54.9, SEVERE), (55, NO_TRAVEL), (80, NO_TRAVEL),
])
def test_wind_thresholds_light_load(mph, expected):
    assert wind_level(mph, LIGHT) == expected


@pytest.mark.parametrize("rain,expected", [
    (0.09, LOW), (0.10, MODERATE), (0.24, MODERATE), (0.25, HIGH), (0.49, HIGH),
    (0.50, SEVERE), (1.00, SEVERE), (1.01, NO_TRAVEL),
])
def test_rain_thresholds(rain, expected):
    assert rain_level(rain) == expected


@pytest.mark.parametrize("snow,expected", [
    (0.4, LOW), (0.5, MODERATE), (0.99, MODERATE), (1.0, HIGH), (1.99, HIGH),
    (2.0, SEVERE), (3.0, SEVERE), (3.01, NO_TRAVEL),
])
def test_snow_thresholds(snow, expected):
    assert snow_level(snow) == expected


def test_load_rule_45_to_54_mph_over_30k_is_no_travel():
    assert wind_level(50, 30_000) == SEVERE      # exactly 30,000 is NOT over 30,000
    assert wind_level(50, 30_001) == NO_TRAVEL
    assert wind_level(45, 35_000) == NO_TRAVEL


def test_load_rule_35_to_44_mph_over_40k_is_severe():
    assert wind_level(40, 40_000) == HIGH        # exactly 40,000 is NOT over 40,000
    assert wind_level(40, 40_001) == SEVERE
    assert wind_level(35, 60_000) == SEVERE


def test_no_travel_wind_ignores_load():
    assert wind_level(55, 0) == NO_TRAVEL


def test_load_rules_do_not_touch_calm_wind():
    assert wind_level(20, 80_000) == LOW
    assert wind_level(30, 80_000) == MODERATE


def test_checkpoint_takes_worst_condition_and_names_it():
    w = {"wind_mph": 10, "rain_in_hr": 0.6, "snow_in_hr": 0.5, "gust_mph": 0}
    out = classify_checkpoint(w, LIGHT)
    assert out["level"] == SEVERE and out["label"] == "Severe"
    assert out["main_factor"] == "rain"
    assert out["by_condition"] == {"wind": LOW, "rain": SEVERE, "snow": MODERATE}


def test_clear_weather_has_no_main_factor():
    w = {"wind_mph": 5, "rain_in_hr": 0, "snow_in_hr": 0, "gust_mph": 0}
    assert classify_checkpoint(w, LIGHT)["main_factor"] is None


def test_checkpoint_applies_load_rule():
    w = {"wind_mph": 50, "rain_in_hr": 0, "snow_in_hr": 0, "gust_mph": 0}
    assert classify_checkpoint(w, 20_000)["level"] == SEVERE
    assert classify_checkpoint(w, 35_000)["level"] == NO_TRAVEL


def test_miles_owned_splits_halfway_and_sums_to_total():
    cps = [{"mile": m} for m in (0, 10, 20, 25)]
    owned = miles_owned(cps)
    assert owned == [5, 10, 7.5, 2.5]
    assert sum(owned) == 25


def test_miles_owned_single_point():
    assert miles_owned([{"mile": 0}]) == [0.0]


def test_summarize_route():
    s = summarize_route([LOW, SEVERE, HIGH], [5, 10, 5], 3600)
    assert s["severe_miles"] == 10 and s["high_miles"] == 5 and s["no_travel_miles"] == 0
    assert s["avg_risk"] == 2.0          # (0*5 + 3*10 + 2*5) / 20
    assert s["worst_label"] == "Severe"
    assert s["miles_by_level"]["Low"] == 5
