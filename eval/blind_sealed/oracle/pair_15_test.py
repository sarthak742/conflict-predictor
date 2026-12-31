import pytest

from stationkit.errors import ParseError
from stationkit.parser import parse_batch, parse_text


def test_parse_text_skips_malformed_lines():
    text = "t1,temp,21.5,100\nnot a reading\n\nt1,temp,22.0,200\n"
    assert [x.value for x in parse_text(text)] == [21.5, 22.0]


def test_parse_batch_strict_by_default():
    with pytest.raises(ParseError):
        parse_batch(["garbage"])
