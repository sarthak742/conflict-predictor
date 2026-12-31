from stationkit.models import Sensor, SensorRegistry
from stationkit.stats import inventory


def make():
    registry = SensorRegistry([Sensor("t1", "temp"), Sensor("t2", "temp"), Sensor("w1", "wind")])
    registry.deactivate("t2")
    return registry


def test_inventory_counts_inactive_sensors():
    assert inventory(make())["temp"] == {"total": 2, "active": 1}


def test_find_defaults_to_active():
    assert [s.sensor_id for s in make().find()] == ["t1", "w1"]
