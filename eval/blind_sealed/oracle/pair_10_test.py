import pytest

from stationkit.errors import ParseError
from stationkit.parser import parse_range, parse_timestamp


def test_parse_range():
    assert parse_range("100..200") == (100, 200)
    assert parse_range("100..soon") is None
    assert parse_range("100") is None


def test_timestamp_error_type():
    with pytest.raises(ParseError):
        parse_timestamp("soon")
