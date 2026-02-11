import asyncio
import shutil
from hashlib import sha256
from time import sleep
from uuid import uuid4
from pathlib import Path

import pytest
import pytest_asyncio
from aiofiles import os as async_os

from time import time
from vayu.cache import Cache, FileCache, MemoryCache, Pickler


async def x(n, *args, **kwargs):
    await asyncio.sleep(0.1)
    return n**2


def x_sync(n, *args, **kwargs):
    sleep(0.1)
    return n**2


@pytest_asyncio.fixture
async def file_cache():
    path = f"/tmp/cache-{uuid4()}"
    await async_os.mkdir(path)
    cache = FileCache(path, serializer=Pickler())
    yield cache
    shutil.rmtree(path)


@pytest.mark.asyncio
async def test_file_cache(file_cache):
    t = time()
    assert await file_cache.cached(ttl=10, log=False)(x)(2) == 4
    pytest.approx(0.1, time() - t, 1e-3)
    keys = await async_os.listdir(file_cache._path)
    assert len(keys) == 1
    key = keys[0]

    t = time()
    assert await file_cache.cached(ttl=10, log=False)(x)(2) == 4
    # File cache should be used so the time should be close to 0.
    pytest.approx(0, time() - t, 1e-3)

    t = time()
    await async_os.remove(Path(file_cache._path) / key)
    assert await file_cache.cached(ttl=10, log=False)(x)(2) == 4
    # Cache should be refreshed so the time should be close to 0.1.
    pytest.approx(0.1, time() - t, 1e-3)

    await asyncio.sleep(0.1)
    t = time()
    assert await file_cache.cached(ttl=10, log=False)(x)(2) == 4
    # Cache should be refreshed so the time should be close to 0.1.
    pytest.approx(0.1, time() - t, 1e-3)

    assert len(await async_os.listdir(file_cache._path)) == 1


async def foo(a, b, c=1, d=2):
    return 0


@pytest.mark.asyncio
async def test_cache_key(file_cache):
    await file_cache.cached(ttl=10, log=False)(foo)(1, 2, 3, d=4)
    key = (await async_os.listdir(file_cache._path))[0]
    pre, post = key.split(":")
    assert pre == f"{foo.__module__}.{foo.__name__}"
    assert post == sha256("1,2,3,d=4".encode()).hexdigest()


@pytest.mark.asyncio
async def test_cache_key_with_prefix(file_cache):
    await file_cache.cached(prefix="xyz", ttl=10, log=False)(foo)(1, 2, 3, d=4)
    key = (await async_os.listdir(file_cache._path))[0]
    pre, post = key.split(":")
    assert pre == "xyz"
    assert post == sha256("1,2,3,d=4".encode()).hexdigest()


@pytest.mark.asyncio
async def test_cache_key_with_str_key(file_cache):
    await file_cache.cached(key="foo", ttl=10, log=False)(foo)(1, 2, 3, d=4)
    key = (await async_os.listdir(file_cache._path))[0]
    assert key == "foo"


@pytest.mark.asyncio
async def test_cache_key_with_func_key(file_cache):
    key_fn = lambda *args, **kwargs: "bar"
    await file_cache.cached(key=key_fn, ttl=10, log=False)(foo)(1, 2, 3, d=4)
    key = (await async_os.listdir(file_cache._path))[0]
    print(key)
    pre, post = key.split(":")
    assert pre == f"{foo.__module__}.{foo.__name__}"
    assert post == "bar"


# --- Sync function tests ---


def test_file_cache_sync():
    path = f"/tmp/cache-{uuid4()}"
    cache = FileCache(path, serializer=Pickler())
    try:
        cached_fn = cache.cached(ttl=10, log=False)(x_sync)

        t = time()
        assert cached_fn(3) == 9
        assert time() - t >= 0.09  # cache miss, actual computation

        t = time()
        assert cached_fn(3) == 9
        assert time() - t < 0.05  # cache hit, should be fast
    finally:
        shutil.rmtree(path)


def test_memory_cache_sync():
    cache = MemoryCache()
    cached_fn = cache.cached(ttl=10, log=False)(x_sync)

    t = time()
    assert cached_fn(5) == 25
    assert time() - t >= 0.09  # cache miss

    t = time()
    assert cached_fn(5) == 25
    assert time() - t < 0.05  # cache hit


def test_sync_evict():
    cache = MemoryCache()
    cached_fn = cache.cached(ttl=10, log=False)(x_sync)

    assert cached_fn(4) == 16
    cached_fn.evict(4)

    t = time()
    assert cached_fn(4) == 16
    assert time() - t >= 0.09  # cache miss after evict
