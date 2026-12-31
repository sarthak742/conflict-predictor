from stationkit import config
from stationkit.store import batch_count, batched


def test_batch_count_matches_batched():
    for size in (0, 1, 100, 101, 250, 251, 501):
        lines = ["x"] * size
        assert batch_count(lines) == len(batched(lines))


def test_new_batch_size():
    assert config.MAX_BATCH_SIZE == 250
    assert batch_count(["x"] * 251) == 2
