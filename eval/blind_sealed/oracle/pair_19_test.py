from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.store import ReadingStore, ingest_report

LINES = ["t1,temp,21.5,100", "t1,temp,22.5,200"]


def test_first_ingest_stores_everything():
    assert ingest_report(LINES, ReadingStore()) == {"stored": 2, "duplicates": 0}


def test_second_ingest_reports_duplicates():
    store = ReadingStore()
    ingest_report(LINES, store)
    assert ingest_report(LINES, store)["duplicates"] == 2


def test_resent_reading_replaces_old_one():
    store = ReadingStore()
    store.add(r(20.0, ts=1))
    store.add(r(25.0, ts=1))
    assert store.latest("t1").value == 25.0
