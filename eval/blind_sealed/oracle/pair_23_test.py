from stationkit import parser


def test_iter_readings():
    lines = ["# c", "t1,temp,21.5,100", "garbage", "t1,temp,22.0,200"]
    assert [x.value for x in parser.iter_readings(lines)] == [21.5, 22.0]


def test_new_name():
    assert parser.parse_reading("t1,temp,21.5,100").value == 21.5
