from datetime import timedelta

import pytest

from vayu.common import (
    camel_or_space_to_snake,
    Interval,
    retry,
    add_jitter,
    group,
)


# --- Tests for camel_or_space_to_snake ---
def test_camel_or_space_to_snake_camel():
    assert camel_or_space_to_snake("CamelCase") == "camel_case"
    assert camel_or_space_to_snake("camel case") == "camel_case"
    assert camel_or_space_to_snake("already_snake_case") == "already_snake_case"

    input_str = "Mixed ExampleTest"
    expected = "mixed__example_test"
    assert camel_or_space_to_snake(input_str) == expected
    assert camel_or_space_to_snake("") == ""


# --- Tests for Interval class ---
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


def test_interval_intersection_non_overlapping():
    i1 = Interval(1, 3)
    i2 = Interval(5, 7)
    # Intersection of non-overlapping intervals produces an invalid interval,
    # which should raise an assertion error during __post_init__.
    with pytest.raises(ValueError):
        _ = i1 & i2


def test_interval_str():
    i = Interval(1, 5)
    expected_str = "[1 — 5]"
    assert str(i) == expected_str


# --- Tests for the retry decorator (synchronous functions) ---


def test_retry_success():
    call_count = {"count": 0}

    @retry(ValueError, tries=5, delay=0.01, backoff=1)
    def sometimes_fail():
        call_count["count"] += 1
        if call_count["count"] < 3:
            raise ValueError("fail")
        return "success"

    result = sometimes_fail()
    assert result == "success"
    # Expect exactly 3 calls: first two failures then success.
    assert call_count["count"] == 3


def test_retry_failure():
    @retry(ValueError, tries=3, delay=0.01, backoff=1)
    def always_fail():
        raise ValueError("always fails")

    with pytest.raises(ValueError):
        always_fail()


# --- Tests for the retry decorator (asynchronous functions) ---


@pytest.mark.asyncio
async def test_retry_async_success():
    call_count = {"count": 0}

    @retry(ValueError, tries=5, delay=0.01, backoff=1)
    async def async_sometimes_fail():
        call_count["count"] += 1
        if call_count["count"] < 3:
            raise ValueError("fail")
        return "async success"

    result = await async_sometimes_fail()
    assert result == "async success"
    assert call_count["count"] == 3


@pytest.mark.asyncio
async def test_retry_async_failure():
    @retry(ValueError, tries=3, delay=0.01, backoff=1)
    async def async_always_fail():
        raise ValueError("always fails async")

    with pytest.raises(ValueError):
        await async_always_fail()


# --- Tests for add_jitter ---


def test_add_jitter_with_number():
    n = 10
    jitter_percentage = 20
    # Run multiple times to check range.
    for _ in range(100):
        result = add_jitter(n, jitter_percentage)
        lower_bound = n * (1 - jitter_percentage / 100)
        upper_bound = n * (1 + jitter_percentage / 100)
        assert lower_bound <= result <= upper_bound


def test_add_jitter_with_timedelta():
    base = timedelta(seconds=10)
    jitter_percentage = 20
    for _ in range(20):
        result = add_jitter(base, jitter_percentage)
        lower_bound = base.total_seconds() * (1 - jitter_percentage / 100)
        upper_bound = base.total_seconds() * (1 + jitter_percentage / 100)
        # Compare the total seconds in the resulting timedelta.
        assert lower_bound <= result.total_seconds() <= upper_bound


# --- Tests for group function ---


def test_group_numbers():
    data = [1, 2, 3, 4, 5, 6]
    grouped = group(data, key=lambda x: x % 2)
    # Expected grouping: even numbers and odd numbers.
    assert grouped[0] == [2, 4, 6]
    assert grouped[1] == [1, 3, 5]


def test_group_empty():
    data = []
    grouped = group(data, key=lambda x: x)
    assert grouped == {}
