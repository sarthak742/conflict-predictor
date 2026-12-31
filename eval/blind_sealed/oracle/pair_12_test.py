from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.stats import format_reading, format_table


def test_format_table():
    assert format_table([r(21.46), r(19.0, sid="t2")]) == "t1 21.5 C\nt2 19.0 C"


def test_default_precision():
    assert format_reading(r(21.46)) == "t1 21.46 C"
