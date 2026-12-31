import pytest

from stationkit.models import Reading
from stationkit.units import convert, in_range, normalize


def test_cyclone_gusts_are_valid():
    assert in_range(Reading("w1", "wind", 100.0, 0))
    assert not in_range(Reading("w1", "wind", 116.0, 0))


def test_knots():
    assert convert(100.0, "kn", "m/s") == pytest.approx(51.4444)
    assert in_range(normalize(Reading("w1", "wind", 200.0, 0, "kn")))
