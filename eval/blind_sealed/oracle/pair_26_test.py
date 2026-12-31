from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import rate_of_change
from stationkit.store import ReadingStore


def test_rate_of_change():
    store = ReadingStore()
    assert rate_of_change(store, "t1") == 0.0
    store.add_many([r(10.0, ts=0), r(99.0, ts=50), r(16.0, ts=120)])
    assert rate_of_change(store, "t1") == 0.05


def test_readings_is_a_tuple():
    assert ReadingStore().readings("t1") == ()
