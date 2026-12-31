from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.alerts import spikes
from stationkit.stats import moving_average


def test_spike_is_found():
    readings = [r(20.0, ts=1), r(20.0, ts=2), r(20.0, ts=3), r(30.0, ts=4), r(20.0, ts=5)]
    assert len(spikes(readings, delta=5.0)) == 1


def test_size_keyword():
    assert moving_average([1, 2, 3, 4], size=2) == [1, 1.5, 2.5, 3.5]
