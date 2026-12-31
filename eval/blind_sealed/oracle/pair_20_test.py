from stationkit.models import Reading, Sensor


def test_calibrate_applies_offset():
    sensor = Sensor("t1", "temp", offset=-0.4)
    assert sensor.calibrate(Reading("t1", "temp", 20.0, 1)).value == 19.6


def test_readings_are_hashable():
    assert len({Reading("t1", "temp", 20.0, 1), Reading("t1", "temp", 20.0, 1)}) == 1
