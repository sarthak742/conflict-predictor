import pytest

from stationkit import errors
from stationkit.units import can_convert, convert


def test_can_convert():
    assert can_convert("C", "F")
    assert can_convert("C", "C")
    assert can_convert("C", "furlongs") is False


def test_convert_raises_domain_error():
    with pytest.raises(errors.UnitError):
        convert(1.0, "C", "furlongs")
