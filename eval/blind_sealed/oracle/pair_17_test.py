from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import summarize

READINGS = [r(3.0, ts=10), r(9.0, ts=20), r(1.0, ts=30)]


def test_last_is_most_recent():
    assert summarize(READINGS)["last"] == 1.0


def test_median():
    assert summarize(READINGS)["median"] == 3.0
