from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.store import BoundedStore


def test_capacity_holds_for_single_adds():
    store = BoundedStore(capacity=2)
    for ts in (10, 30, 20, 40):
        store.add(r(float(ts), ts=ts))
    assert [x.timestamp for x in store.readings("t1")] == [30, 40]


def test_capacity_holds_for_batches():
    store = BoundedStore(capacity=2)
    store.add_many([r(float(ts), ts=ts) for ts in (1, 2, 3, 4, 5)])
    assert [x.timestamp for x in store.readings("t1")] == [4, 5]
    assert len(store) == 2
