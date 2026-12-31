from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import summarize
from stationkit.store import ReadingStore, daily_means


def test_daily_means_per_day():
    store = ReadingStore()
    store.add_many([r(10.0, ts=0), r(20.0, ts=3600), r(30.0, ts=2 * 86400 + 5)])
    assert daily_means(store, "t1", 0, 3) == [15.0, None, 30.0]


def test_summary_object():
    assert summarize([r(1.0), r(3.0)]).mean == 2.0
