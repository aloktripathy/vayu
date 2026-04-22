import pytest

from vayu.interval import Interval


def test_interval_valid_range():
    inter = Interval(1, 5)
    assert inter.range == 4


def test_interval_contains_number():
    inter = Interval(1, 5)
    # Test boundaries and inside/outside.
    assert 1 in inter
    assert 3 in inter
    assert 5 in inter
    assert 0 not in inter
    assert 6 not in inter


def test_interval_contains_interval():
    inter = Interval(1, 5)
    sub = Interval(2, 4)
    # An interval is contained if both its start and end are within.
    assert sub in inter
    not_sub = Interval(0, 2)
    assert not (not_sub in inter)


def test_interval_add_and_subtract():
    inter = Interval(1, 5)
    added = inter + 2  # should yield Interval(3, 7)
    subtracted = inter - 1  # should yield Interval(0, 4)
    assert added.start == 3 and added.end == 7
    assert subtracted.start == 0 and subtracted.end == 4


def test_interval_mul():
    inter = Interval(2, 6)
    scaled = inter * 3
    assert scaled.start == 6 and scaled.end == 18


def test_interval_union_and_intersection():
    i1 = Interval(1, 5)
    i2 = Interval(3, 7)
    union_interval = i1 | i2  # union of i1 and i2
    intersection_interval = i1 & i2  # intersection of i1 and i2
    assert union_interval.start == 1 and union_interval.end == 7
    assert intersection_interval.start == 3 and intersection_interval.end == 5


def test_interval_union_gap_raises():
    i1 = Interval(1, 3)
    i2 = Interval(5, 7)
    # Without allowing gaps, union should raise a ValueError.
    with pytest.raises(ValueError):
        Interval.union([i1, i2])
    # With allow_gaps=True, union returns an interval spanning from the first start to last end.
    union_gap = Interval.union([i1, i2], allow_gaps=True)
    assert union_gap.start == 1 and union_gap.end == 7


def test_interval_intersection_touching_endpoints():
    # [1, 3] and [3, 5] meet at a single point; intersection should be Interval(3, 3).
    i1 = Interval(1, 3)
    i2 = Interval(3, 5)
    inter = i1 & i2
    assert inter.start == 3 and inter.end == 3
    assert inter.range == 0


def test_interval_intersection_non_overlapping():
    i1 = Interval(1, 3)
    i2 = Interval(5, 7)
    # Non-overlapping intervals have no intersection,
    # so Interval.intersection raises ValueError before constructing a result.
    with pytest.raises(ValueError):
        _ = i1 & i2


def test_interval_str():
    i = Interval(1, 5)
    expected_str = "[1 — 5]"
    assert str(i) == expected_str
