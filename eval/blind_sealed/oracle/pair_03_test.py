from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.alerts import coverage_alert
from stationkit.stats import completeness


def test_low_coverage_is_reported():
    alert = coverage_alert("t1", [r(1.0, ts=1), r(2.0, ts=2)], 10)
    assert alert is not None
    assert alert.level == "warning"


def test_full_coverage_is_quiet():
    assert coverage_alert("t1", [r(1.0, ts=i) for i in range(10)], 10) is None


def test_completeness_is_a_percentage():
    assert completeness([r(1.0)], 4) == 25.0
