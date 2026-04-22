from datetime import timedelta

import pytest

from vayu.common import (
    camel_or_space_to_snake,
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
