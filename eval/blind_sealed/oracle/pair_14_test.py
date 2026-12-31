from stationkit.stats import iqr, percentile


def test_iqr():
    assert iqr([1, 2, 3, 4, 5, 6, 7, 8]) == 4


def test_percent_keyword():
    assert percentile([5, 1, 4, 2, 3], percent=50) == 3
