from stationkit.alerts import GaleRule
from stationkit.models import Reading


def test_gale_given_in_kmh():
    rule = GaleRule()
    assert rule.check(Reading("w1", "wind", 90.0, 0, "km/h")) is not None
    assert rule.check(Reading("w1", "wind", 36.0, 0, "km/h")) is None


def test_gale_given_in_ms():
    rule = GaleRule()
    assert rule.check(Reading("w1", "wind", 25.0, 0, "m/s")) is not None
    assert rule.check(Reading("w1", "wind", 10.0, 0, "m/s")) is None


def test_default_wind_unit():
    assert Reading("w1", "wind", 3.0, 0).unit == "km/h"
