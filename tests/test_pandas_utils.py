import math
import datetime
from datetime import datetime as dt
from pathlib import Path

import pandas as pd
import pytest

from vayu.pandas_utils import (
    _validate_libraries,
    concat_frame_from_dir,
    slice_frame,
    is_frame_empty,
    get_frame_window,
    split_frame,
    select_frame,
    select_series,
    _selector,
)
from vayu.interval import Interval
from vayu.time_utils import TimeWindow, from_timestamp


# ---------------------------
# _validate_libraries tests
# ---------------------------
def test_validate_libraries_success():
    # Should not raise if pandas is installed.
    _validate_libraries()


def test_validate_libraries_error(monkeypatch):
    # Simulate pandas not installed by setting the module-level pd to None.
    import vayu.pandas_utils as pu

    monkeypatch.setattr(pu, "pd", None)
    with pytest.raises(ImportError):
        pu._validate_libraries()


# ---------------------------
# concat_frame_from_dir tests
# ---------------------------
def test_concat_frame_from_dir(tmp_path, monkeypatch):
    # Create two CSV files with simple data.
    df1 = pd.DataFrame({"A": [1, 2], "B": [3, 4]})
    df2 = pd.DataFrame({"A": [5, 6], "B": [7, 8]})
    file1 = tmp_path / "test_file1.csv"
    file2 = tmp_path / "test_file2.csv"
    df1.to_csv(file1, index=False)
    df2.to_csv(file2, index=False)

    # Call the function with a prefix so that files become a sorted list.
    result = concat_frame_from_dir(str(tmp_path), prefix="test", extension="csv", progress=False)
    assert isinstance(result, pd.DataFrame)
    # Total rows should be sum of rows from both CSV files.
    assert len(result) == 4
    # Check that the values from both dataframes exist.
    assert set(result["A"]) == {1, 2, 5, 6}


# ---------------------------
# slice_frame tests
# ---------------------------
def test_slice_frame_without_key_and_level():
    # Create a DataFrame with numeric index.
    df = pd.DataFrame({"A": range(10)})
    # Create an Interval to slice from index 3 to 6.
    interval = Interval(start=3, end=6)
    sliced = slice_frame(interval, df)
    # For numeric indices with .loc slicing, the slice is inclusive.
    expected = df.loc[3:6, :]
    pd.testing.assert_frame_equal(sliced, expected)


def test_slice_frame_with_key():
    # Create a DataFrame with a column 'time'.
    df = pd.DataFrame({"time": range(10), "value": list("abcdefghij")})
    interval = Interval(start=3, end=6)
    sliced = slice_frame(interval, df, key="time", axis=0)
    expected = df[(df["time"] >= 3) & (df["time"] <= 6)]
    pd.testing.assert_frame_equal(sliced, expected)


def test_slice_frame_with_level():
    # Create a multi-index DataFrame.
    arrays = [
        [1, 1, 2, 2, 3, 3],
        [10, 20, 10, 20, 10, 20],
    ]
    index = pd.MultiIndex.from_arrays(arrays, names=("first", "second"))
    df = pd.DataFrame({"A": range(6)}, index=index)
    # Slice on the first level between 1 and 2.
    interval = Interval(start=1, end=2)
    sliced = slice_frame(interval, df, level=0)
    # Expected slicing using pd.IndexSlice on multi-index.
    expected = df.loc[(slice(1, 2),), :]
    pd.testing.assert_frame_equal(sliced, expected)


def test_slice_frame_exclude():
    df = pd.DataFrame({"A": range(10)})
    interval = Interval(start=3, end=6)
    sliced = slice_frame(interval, df, exclude=True)
    expected = df.loc[df.index.difference(df.loc[3:6].index), :]
    pd.testing.assert_frame_equal(sliced, expected)


# ---------------------------
# is_frame_empty tests
# ---------------------------
def test_is_frame_empty():
    assert is_frame_empty(None) is True
    assert is_frame_empty(pd.DataFrame()) is True
    assert is_frame_empty(pd.Series([])) is True
    assert is_frame_empty(pd.DataFrame({"A": [1]})) is False


# ---------------------------
# get_frame_window tests
# ---------------------------
def test_get_frame_window_index():
    # Create a DataFrame with a datetime index.
    dates = pd.date_range("2023-01-01", periods=5, freq="D")
    df = pd.DataFrame({"A": range(5)}, index=dates)
    window = get_frame_window(df)
    expected_start = from_timestamp(dates.min().timestamp())
    expected_end = from_timestamp(dates.max().timestamp())
    assert window.start == expected_start
    assert window.end == expected_end


def test_get_frame_window_column():
    # Create a DataFrame with a datetime column.
    dates = pd.date_range("2023-02-01", periods=4, freq="D")
    df = pd.DataFrame({"time": dates, "value": [10, 20, 30, 40]})
    window = get_frame_window(df, column="time")
    expected_start = from_timestamp(dates.min().timestamp())
    expected_end = from_timestamp(dates.max().timestamp())
    assert window.start == expected_start
    assert window.end == expected_end


def test_get_frame_window_empty():
    empty_df = pd.DataFrame()
    window = get_frame_window(empty_df)
    assert window is None


# ---------------------------
# split_frame tests
# ---------------------------
def test_split_frame_float():
    df = pd.DataFrame({"A": range(4)})
    part1, part2 = split_frame(df, 0.5)
    expected1 = df.iloc[:2]  # floor(4 * 0.5) = 2
    expected2 = df.iloc[2:]
    pd.testing.assert_frame_equal(part1, expected1)
    pd.testing.assert_frame_equal(part2, expected2)


def test_split_frame_int():
    s = pd.Series(range(10))
    part1, part2 = split_frame(s, 3)
    expected1 = s.iloc[:3]
    expected2 = s.iloc[3:]
    pd.testing.assert_series_equal(part1, expected1)
    pd.testing.assert_series_equal(part2, expected2)


def test_split_frame_datetime():
    # Create a Series with a datetime index.
    dates = pd.date_range("2023-01-01", periods=5, freq="D")
    s = pd.Series(range(5), index=dates)
    split_point = dates[2]
    part1, part2 = split_frame(s, split_point)
    expected1 = s.loc[:split_point]
    expected2 = s.loc[split_point:]
    pd.testing.assert_series_equal(part1, expected1)
    pd.testing.assert_series_equal(part2, expected2)


# ---------------------------
# select_frame tests
# ---------------------------
def test_select_frame_simple():
    df = pd.DataFrame(
        {
            "A": [1, 2, 3, 4, 5],
            "B": ["a", "b", "a", "b", "a"],
        }
    )
    # Filter rows where A equals 3.
    result = select_frame(df, A=3)
    expected = df[df["A"] == 3]
    pd.testing.assert_frame_equal(result, expected)


def test_select_frame_with_operator():
    df = pd.DataFrame({"A": [10, 20, 30, 40, 50]})
    # Filter rows where A > 20 (using "A__gt").
    result = select_frame(df, A__gt=20)
    expected = df[df["A"] > 20]
    pd.testing.assert_frame_equal(result, expected)


def test_select_frame_interval():
    df = pd.DataFrame({"A": [1, 2, 3, 4, 5]})
    interval = Interval(start=2, end=4)
    # When condition is an Interval, select_frame should call slice_frame internally.
    result = select_frame(df, A=interval)
    expected = df[(df["A"] >= 2) & (df["A"] <= 4)]
    pd.testing.assert_frame_equal(result, expected)


# ---------------------------
# select_series tests
# ---------------------------
def test_select_series_simple():
    s = pd.Series([5, 10, 15, 20])
    result = select_series(s, eq=15)
    expected = s[s == 15]
    pd.testing.assert_series_equal(result, expected)


def test_select_series_with_operator():
    s = pd.Series([10, 20, 30, 40])
    result = select_series(s, gt=25)
    expected = s[s > 25]
    pd.testing.assert_series_equal(result, expected)


def test_select_series_with_interval():
    s = pd.Series([1, 2, 3, 4, 5, 6])
    interval = Interval(start=3, end=5)
    # The implementation filters the series in two steps and combines via bitwise &.
    result = select_series(s, eq=interval)
    mask = (s >= 3) & (s <= 5)
    expected = s[mask]
    pd.testing.assert_series_equal(result, expected)


# ---------------------------
# _selector tests
# ---------------------------
@pytest.mark.parametrize(
    "op, condition, func",
    [
        ("eq", 3, lambda s: s == 3),
        ("ne", 3, lambda s: s != 3),
        ("gt", 2, lambda s: s > 2),
        ("gte", 2, lambda s: s >= 2),
        ("lt", 3, lambda s: s < 3),
        ("lte", 3, lambda s: s <= 3),
        ("in", [2, 3], lambda s: s.isin([2, 3])),
        ("isin", [2, 3], lambda s: s.isin([2, 3])),
        ("nin", [2, 3], lambda s: ~s.isin([2, 3])),
        ("notin", [2, 3], lambda s: ~s.isin([2, 3])),
    ],
)
def test_selector_ops(op, condition, func):
    s = pd.Series([1, 2, 3, 4])
    mask = _selector(s, op, condition)
    expected = func(s)
    pd.testing.assert_series_equal(mask, expected)


def test_selector_isna():
    s = pd.Series([1, None, 3, None])
    mask = _selector(s, "isna", True)
    expected = s.isna()
    pd.testing.assert_series_equal(mask, expected)


def test_selector_isnull():
    s = pd.Series([1, None, 3, None])
    mask = _selector(s, "isnull", True)
    expected = s.isna()
    pd.testing.assert_series_equal(mask, expected)
