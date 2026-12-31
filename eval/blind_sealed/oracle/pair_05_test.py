from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit import stats


def test_sensor_means():
    readings = [r(1.0, sid="a"), r(2.0, sid="b"), r(3.0, sid="a")]
    assert stats.sensor_means(readings) == {"a": 2.0, "b": 2.0}


def test_new_name():
    assert list(stats.by_sensor([r(1.0, sid="a")])) == ["a"]
