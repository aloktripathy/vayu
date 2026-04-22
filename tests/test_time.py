import datetime as dt
import time
import pytest
from zoneinfo import ZoneInfo

from vayu.time_utils import (
    epoch_time,
    time_now,
    min_time,
    max_time,
    ts_ms,
    utc_datetime,
    local_datetime,
    from_timestamp,
    from_z_string,
    TimeWindow,
    timeit,
    to_human_readable_time,
)
from vayu import time_utils as vt

vt.TZ = ZoneInfo("Asia/Kolkata")

# --- Tests for basic time functions ---


def test_epoch_time():
    et = epoch_time()
    # Its timestamp should be 0 regardless of the timezone.
    assert ts_ms(et) == 0


def test_time_now():
    t = time.time()
    now_without_ms = time_now(with_ms=False)
    now_with_ms = time_now(with_ms=True)
    # Without milliseconds, microsecond part should be zero.
    assert now_without_ms.microsecond == 0
    # With milliseconds, microsecond may be nonzero.
    assert now_with_ms.microsecond >= 0
    assert round(now_with_ms.timestamp(), 3) == round(
        dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).timestamp(), 3
    )
    assert now_with_ms.tzinfo == vt.TZ
    assert time_now(local=False).tzinfo == dt.UTC


def test_min_max_time():
    d = dt.date(2023, 1, 1)
    min_t = min_time(d)
    max_t = max_time(d)
    print(min_t, max_t)
    # min_time should be at the very start of the day.
    assert min_t.hour == 0 and min_t.minute == 0 and min_t.second == 0
    # max_time should be at the very end of the day.
    assert max_t.hour == 23 and max_t.minute == 59 and max_t.second == 59

    # Check that the timezone is set to UTC.
    assert min_t.tzinfo == dt.UTC
    assert max_t.tzinfo == dt.UTC

    min_t = min_time(d, tz=vt.TZ)
    max_t = max_time(d, tz=vt.TZ)
    assert min_t.hour == 0 and min_t.minute == 0 and min_t.second == 0
    assert max_t.hour == 23 and max_t.minute == 59 and max_t.second == 59
    assert min_t.tzinfo == vt.TZ


def test_ts_ms():
    t = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    ms = ts_ms(t)
    # 2021-01-01 00:00:00 UTC is 1609459200000 milliseconds from epoch.
    assert ms == 1609459200000


def test_utc_datetime():
    t = utc_datetime(2021, 1, 1, 12, 30, 15)
    # Check that the tzinfo is UTC and the time components are correct.
    assert t.tzinfo == dt.timezone.utc
    assert t.hour == 12 and t.minute == 30 and t.second == 15


def test_local_datetime():
    tz = ZoneInfo("UTC")
    t = local_datetime(2021, 1, 1, 12, 30, 15, tz=tz)
    # Check that the provided timezone is set.
    assert t.tzinfo == tz


def test_from_timestamp():
    # When passing a seconds timestamp.
    t1 = from_timestamp(1609459200)
    assert int(t1.timestamp()) == 1609459200

    # When passing a milliseconds timestamp.
    t2 = from_timestamp(1609459200000)
    assert int(t2.timestamp()) == 1609459200


def test_from_z_string():
    iso_str = "2021-01-01T00:00:00Z"
    t = from_z_string(iso_str)
    # The resulting datetime should be timezone aware with zero offset.
    assert t.tzinfo.utcoffset(t) == dt.timedelta(0)


# --- Tests for TimeWindow class and its methods ---


def test_timewindow_duration():
    start = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    end = dt.datetime(2021, 1, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
    tw = TimeWindow(start, end)
    assert tw.duration == dt.timedelta(hours=1)


def test_timewindow_ms():
    start = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    end = dt.datetime(2021, 1, 1, 0, 0, 1, tzinfo=dt.timezone.utc)
    tw = TimeWindow(start, end)
    # Start and end in milliseconds.
    assert tw.start_ms == 1609459200000
    assert tw.end_ms == 1609459201000
    tw_new = TimeWindow.from_timestamp(tw.start_ms, tw.end_ms, tz=dt.UTC)
    assert tw_new.start == start
    assert tw_new.end == end


def test_timewindow_str():
    start = dt.datetime(2021, 1, 1, 12, 0, 0, 123456, tzinfo=dt.timezone.utc)
    end = dt.datetime(2021, 1, 1, 13, 0, 0, 654321, tzinfo=dt.timezone.utc)
    tw = TimeWindow(start, end)
    s = str(tw)
    # The string representation should not include microseconds.
    assert "2021-01-01T12:00:00" in s
    assert "2021-01-01T13:00:00" in s


def test_timewindow_ahead():
    t = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    duration = dt.timedelta(hours=1)
    tw = TimeWindow.ahead(t=t, duration=duration)
    assert tw.start == t
    assert tw.end == t + duration


def test_timewindow_behind():
    t = dt.datetime(2021, 1, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
    duration = dt.timedelta(hours=1)
    tw = TimeWindow.behind(t=t, duration=duration)
    assert tw.start == t - duration
    assert tw.end == t


def test_timewindow_around():
    t = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    duration = dt.timedelta(minutes=30)
    tw = TimeWindow.around(t=t, duration=duration)
    assert tw.start == t - duration
    assert tw.end == t + duration


def test_timewindow_from_date():
    tz = ZoneInfo("UTC")
    tw = TimeWindow.from_date(2021, 1, 1, tz=tz)
    d = dt.date(2021, 1, 1)
    expected_start = min_time(d, tz=tz)
    expected_end = max_time(d, tz=tz)
    assert tw.start == expected_start
    assert tw.end == expected_end


def test_timewindow_invalid():
    # Creating a TimeWindow with start later than end should trigger an assertion.
    start = dt.datetime(2021, 1, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
    end = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.timezone.utc)
    with pytest.raises(AssertionError):
        TimeWindow(start, end)


def test_timewindow_type_mismatch():
    # Passing a datetime for start and a date for end should raise an assertion.
    start = dt.datetime(2021, 1, 1, 0, 0, 0, tzinfo=dt.UTC)
    end = dt.date(2021, 1, 1)
    with pytest.raises(AssertionError):
        TimeWindow(start, end)


def test_timewindow_default_values():
    # When both start and end are None, _validate should set defaults.
    tw = TimeWindow(None, None)
    # Check that start is set to epoch_time() (or its date, depending on internal logic)
    # and end is set to time_now() (or its date).
    # We verify that start is earlier than end.
    assert tw.start.timestamp() < tw.end.timestamp()


# --- Tests for to_human_readable_time ---


def test_to_human_readable_time_timedelta():
    td = dt.timedelta(hours=1, minutes=2, seconds=3)
    assert to_human_readable_time(td) == "1h2m3s"


def test_to_human_readable_time_float():
    # 3661 seconds should be formatted as 1h1m1s.
    hr = to_human_readable_time(3661)
    assert hr == "1h1m1s"


def test_to_human_readable_time_invalid():
    hr = to_human_readable_time(-10)
    assert hr == "invalid-time"


def test_to_human_readable_time_zero():
    hr = to_human_readable_time(0)
    assert hr == "0s"
