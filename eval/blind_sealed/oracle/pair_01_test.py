from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.store import CountingStore


def test_counting_store():
    store = CountingStore()
    assert store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(3.0, ts=2)]) == 2
    assert store.add_many([r(1.0, ts=1), r(4.0, ts=4)]) == 1
    assert (store.offered, store.rejected) == (5, 2)
    assert [x.timestamp for x in store.readings("t1")] == [1, 2, 4]
    assert len(store) == 3
