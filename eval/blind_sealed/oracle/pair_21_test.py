import pytest

from stationkit import errors
from stationkit.alerts import Alert, alert_location
from stationkit.models import Sensor, SensorRegistry


def test_alert_location_for_unknown_sensor():
    registry = SensorRegistry([Sensor("t1", "temp", "roof")])
    assert alert_location(Alert("warning", "t1", "hot"), registry) == "roof"
    assert alert_location(Alert("warning", "zz", "hot"), registry) == "unknown"


def test_registry_raises_domain_error():
    with pytest.raises(errors.UnknownSensorError):
        SensorRegistry().get("zz")
