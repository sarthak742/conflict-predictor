from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.alerts import Alert, StaleRule, should_page


def test_only_critical_alerts_page():
    assert should_page(Alert("critical", "t1", "x"))
    assert not should_page(Alert("warning", "t1", "x"))
    assert not should_page(Alert("info", "t1", "x"))


def test_stale_readings_are_notices():
    assert StaleRule(now=5000).check(r(20.0, ts=0)).level == "notice"
