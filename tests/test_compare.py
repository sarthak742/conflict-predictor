
from compare import ranges_overlap

def test_overlap_shared_line():
    assert ranges_overlap((2, 2), (1, 2)) == True
def test_overlap_far_apart():
    assert ranges_overlap((1, 3), (5, 8)) == False
def test_overlap_same_start():
    assert ranges_overlap((5,5),(5,9))==True
def test_overlap_touching():
    assert ranges_overlap((5, 5), (6, 6)) == False