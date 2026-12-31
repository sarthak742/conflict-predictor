from stationkit.models import Reading


def r(value, ts=0, sid="t1", kind="temp", unit=""):
    return Reading(sid, kind, value, ts, unit)
from stationkit.alerts import ThresholdRule, silent_sensors
from stationkit.models import Sensor, SensorRegistry


def test_silent_sensor_is_reported():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp")])
    alerts = silent_sensors(registry, [r(20.0, sid="t1")])
    assert [(a.sensor_id, a.level) for a in alerts] == [("t2", "warning")]


def test_rule_alert_has_timestamp():
    assert ThresholdRule("temp", 30.0).check(r(35.0, ts=77)).timestamp == 77
