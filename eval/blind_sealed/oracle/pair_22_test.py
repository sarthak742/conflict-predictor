from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.models import Sensor, SensorRegistry
from stationkit.stats import format_located


def test_location_is_shown():
    registry = SensorRegistry([Sensor("t1", "temp", "roof")])
    assert format_located(r(21.46), registry) == "t1 21.5 C @ roof"
    assert format_located(r(21.46, sid="zz"), registry) == "zz 21.5 C"


def test_lookup():
    assert SensorRegistry([Sensor("t1", "temp", "roof")]).lookup("t1").location == "roof"
