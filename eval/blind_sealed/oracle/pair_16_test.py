from stationkit.models import Reading
from stationkit.units import as_fahrenheit, convert


def test_as_fahrenheit():
    shown = as_fahrenheit(Reading("t1", "temp", 21.5, 0))
    assert (shown.value, shown.unit) == (70.7, "F")


def test_convert_ignores_whitespace():
    assert convert(100.0, " C", "F ") == 212.0
