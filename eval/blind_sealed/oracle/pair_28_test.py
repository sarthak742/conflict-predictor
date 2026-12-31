from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import summarize
from stationkit.store import ReadingStore


def test_store_summary():
    store = ReadingStore()
    store.add_many([r(1.0, ts=1), r(2.0, ts=2), r(4.0, ts=3)])
    assert store.summary("t1")["mean"] == 2.33
    assert store.summary("t1")["count"] == 3


def test_digits():
    assert summarize([r(1.0), r(2.0), r(4.0)], digits=4)["mean"] == 2.3333
