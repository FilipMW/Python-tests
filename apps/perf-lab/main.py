"""perf-lab: a tiny service whose performance you control, plus a small shop.

- The endpoints in this file let you check that load tests measure what you expect:
  inject 300 ms of latency, then see whether Locust reports p50 near 300 ms.
- shop.py adds a shop with two APIs, mounted at /store (external) and /admin (internal).
"""
import asyncio
import hashlib
import random
import time

from fastapi import FastAPI, HTTPException, Query

from shop import admin, store

app = FastAPI(title="perf-lab")
app.mount("/store", store)  # docs: /store/docs, spec: /store/openapi.json
app.mount("/admin", admin)  # docs: /admin/docs, spec: /admin/openapi.json

_items: dict[int, dict] = {}
_next_id = 1
_lock = asyncio.Lock()


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/fast")
async def fast() -> dict:
    return {"ok": True}


@app.get("/slow")
async def slow(ms: int = Query(300, ge=0, le=10_000), jitter: int = Query(0, ge=0, le=5_000)) -> dict:
    """Waits `ms` (+/- random jitter) without blocking other requests."""
    delay = ms + random.randint(-jitter, jitter) if jitter else ms
    await asyncio.sleep(max(delay, 0) / 1000)
    return {"slept_ms": delay}


@app.get("/flaky")
async def flaky(fail_rate: float = Query(0.1, ge=0, le=1)) -> dict:
    """Returns HTTP 500 for roughly `fail_rate` of requests."""
    if random.random() < fail_rate:
        raise HTTPException(status_code=500, detail="injected failure")
    return {"ok": True}


@app.get("/cpu")
def cpu(rounds: int = Query(20_000, ge=1, le=2_000_000)) -> dict:
    """CPU-bound work. A sync endpoint runs in a thread pool, so the GIL limits throughput."""
    start = time.perf_counter()
    digest = b"seed"
    for _ in range(rounds):
        digest = hashlib.sha256(digest).digest()
    return {"rounds": rounds, "elapsed_ms": round((time.perf_counter() - start) * 1000, 2)}


@app.post("/items", status_code=201)
async def create_item(item: dict) -> dict:
    global _next_id
    async with _lock:
        item_id = _next_id
        _next_id += 1
    _items[item_id] = {"id": item_id, **item}
    return _items[item_id]


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> dict:
    if item_id not in _items:
        raise HTTPException(status_code=404, detail="not found")
    return _items[item_id]
