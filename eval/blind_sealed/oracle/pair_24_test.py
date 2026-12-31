from stationkit.stats import mean


def test_mean():
    assert mean([0.1] * 10) == 0.1
    assert mean([0.1, 0.2, 0.3]) == 0.2
