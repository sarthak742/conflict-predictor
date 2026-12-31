from stationkit.models import Reading
from stationkit.units import in_range


def test_both_extremes_are_valid():
    assert in_range(Reading("t1", "temp", -80.0, 0))
    assert in_range(Reading("t1", "temp", 65.0, 0))
