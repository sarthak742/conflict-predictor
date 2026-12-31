from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.alerts import UnitThresholdRule


def test_limit_in_fahrenheit():
    rule = UnitThresholdRule("temp", 90.0, "F")
    assert rule.check(r(35.0)) is not None
    assert rule.check(r(30.0)) is None
