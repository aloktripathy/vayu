# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Vayu is a Python utility library providing async-first helpers for caching, time operations, pandas utilities, parallel execution, and more. The base install is dependency-light; pandas/plotly/numpy-backed modules are gated behind the `vayulib[data]` extra.

## Commands

```bash
# Run all tests
uv run pytest tests/

# Run a single test file
uv run pytest tests/test_cache.py

# Run a specific test
uv run pytest tests/test_cache.py::test_file_cache

# Format code
uv run black vayu/ tests/

# Install dependencies
uv sync
```

## Architecture

### Core Modules

- **cache.py** - TTL-based caching with `@cached` decorator. Abstract `Cache` base class with `FileCache` (persistent) and `MemoryCache` (volatile) implementations. Uses `Serializer` abstraction (Pickler, Jsoner).

- **aio.py** - Async utilities: `grab_all_urls()` for concurrent HTTP with rate limiting, `sleep_until_signal()`, `get_first_and_cancel_rest()`, `attach_shutdown_signals()`.

- **time_utils.py** - Timezone-aware datetime helpers: `time_now()`, `TimeWindow` for intervals, `@timeit` decorator. Uses TZ environment variable. (Renamed from `time.py` to avoid stdlib shadowing.)

- **common.py** - `@retry` decorator with exponential backoff, `add_jitter()`, `group()`, `camel_or_space_to_snake()`. (The `TZ` constant lives in `time_utils.py`.)

- **interval.py** - `Interval` dataclass with union/intersection/containment algebra. Extended by `TimeWindow`.

- **pandas_utils.py** - DataFrame operations: `slice_frame()`, `select_frame()`, `split_frame()`, `concat_frame_from_dir()`. Requires `vayulib[data]`. Pandas `.select()` method is opt-in via `vayu.install_pandas_extensions()`.

- **parallel.py** - `ParallelRunner` wrapping ThreadPoolExecutor/ProcessPoolExecutor with progress tracking. `SafeCounter`/`SafeDict` for thread-safe collections.

- **log.py** - Named `"vayu"` logger `L` with `NullHandler` attached. Importing the library does not mutate the root logger or global logging config. Call `configure_logging()` (re-exported at the top level) to opt into the legacy stdout + timezone-aware formatter behavior. Shorthand methods: `L.i`, `L.d`, `L.e`, `L.w`, `L.c`.

### Key Patterns

- **Async-first**: Most operations are async
- **Decorator pattern**: `@cached`, `@retry`, `@timeit`
- **Optional dependencies**: Graceful fallbacks (orjson → json). Data stack (pandas/numpy/plotly) lives under `vayulib[data]`.
- **Deterministic cache keys**: SHA256 hash of args/kwargs

## Testing

- pytest with pytest-asyncio (asyncio_mode = "auto")
- Async tests don't need explicit `@pytest.mark.asyncio` marker
- Black formatting: 100 char line length, Python 3.13 and 3.14 targets
