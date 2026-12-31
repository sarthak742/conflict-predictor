from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import trimmed_mean
from stationkit.store import ReadingStore


def make():
    store = ReadingStore()
    store.add_many([r(50.0, ts=1), r(10.0, ts=2), r(12.0, ts=3), r(11.0, ts=4), r(-40.0, ts=5)])
    return store


def test_trimmed_mean_value():
    assert trimmed_mean(make(), "t1") == 11.0


def test_trimmed_mean_leaves_store_untouched():
    store = make()
    trimmed_mean(store, "t1")
    assert [x.timestamp for x in store.readings("t1")] == [1, 2, 3, 4, 5]
    assert store.latest("t1").value == -40.0
