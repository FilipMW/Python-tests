---
skill: strict-review
created: 2026-12-04T14:02:11+01:00
scope: files
base: __BASE__
files: [api_client.py]
findings: {defects: 6, conventions: 12, nits: 3}
---

**Review: api_client.py** · 21 findings: 6 defects, 12 conventions, 3 nits
No pyproject/ruff config found, so I assumed Python 3.10+ and ruff defaults (88-char lines). I ran the mutable-default behaviour on Python 3.15. httpx isn't installed here, so the httpx claims come from its documented behaviour, not a run.

### Defects
1. `api_client.py:20,23` · **Mutable default `tags=[]`, mutated inside the loop**
   The default list is created once, when the `def` runs, and shared by every call. JS default parameters are evaluated on every call, so this is a classic trap when coming from TS. `.append("bulk")` then grows it on every iteration of every call: `create_users(["a", "b"])` sends `["bulk"]` and then `["bulk", "bulk"]`, and a second call `create_users(["c"])` sends `["bulk", "bulk", "bulk"]`. A caller who passes their own list also gets it modified in place.
   Fix: `tags: list[str] | None = None`, then build a new list once, before the loop: `request_tags = [*(tags or []), "bulk"]`.

2. `api_client.py:12-18` · **Bare `except:` swallows every error and turns it into `None`**
   `except:` catches everything, including `KeyboardInterrupt`, so Ctrl+C during `wait_for_user` is printed as "could not get user" and the loop carries on. Together with the `if status_code == 200` check, `get_user` returns `None` for a 404, a 401, a 500, a DNS failure and your own bugs (see #3), so callers can't tell "no such user" from "the API is down". The `try` also wraps the status check and `r.json()`, not just the call that can fail.
   Fix: decide what `None` means. Usually it means "no such user": return `None` on 404 only and raise on everything else.
   ```python
   response = self._client.get(f"/users/{user_id}")
   if response.status_code == httpx.codes.NOT_FOUND:
       return None
   response.raise_for_status()
   return response.json()
   ```

3. `api_client.py:7,13` · **With the default `token=None`, every `get_user` call silently returns `None`**
   `headers={"Authorization": None}` is rejected by httpx with a `TypeError`, because header values must be `str` or `bytes`. The bare `except` (#2) hides it, so `userClient(url).get_user(1)` prints "could not get user 1" even when the user exists.
   Fix: send the header only when there is a token: `headers = {"Authorization": f"Bearer {token}"} if token else {}`. Whether the `Bearer ` prefix belongs there or is already part of `token` depends on what your API expects. You decide.

4. `api_client.py:24-25` · **`POST /users` sends no auth header and no JSON Content-Type**
   `get_user` sends `Authorization`, but `create_users` doesn't, so it gets a 401 on any API that protects writes. `content=json.dumps(...)` sends the bytes without `Content-Type: application/json`, so many frameworks won't parse the body as JSON (typically a 415 or 422).
   Fix: `httpx.post(url, json={"name": name, "tags": request_tags}, headers=headers)`, or better, use the shared client from #11, which carries the headers for you.

5. `api_client.py:26-27` · **Response is used without a status check, and inactive users are silently dropped**
   An error response (a 400 for a bad name, a 500) usually has no `"active"` key or isn't JSON, so `r.json()["active"]` raises `KeyError`/`JSONDecodeError` halfway through the loop. The users already created are then lost to the caller, who can't clean them up. A user who was created but has `active: false` is also left out of the returned "created" list, even though it exists on the server. `r.json()` is parsed twice as well.
   Fix: call `response.raise_for_status()`, then `user = response.json()` once. Whether inactive users belong in the result is your call: return every created user and let the caller filter, or keep the filter and name the function for it.

6. `api_client.py:32-34` · **`wait_for_user` doesn't wait: 30 requests back to back**
   There is no pause between attempts, so against a fast server it fires 30 requests in a fraction of a second and returns `False` before an eventually consistent backend has caught up. Against a slow one it can block for 30 × the 5 s default timeout. The `30` is a magic number, and `attempt` is never used.
   Fix: make the timing keyword-only parameters (`*, attempts: int = 30, interval: float = 1.0`) and sleep between tries:
   ```python
   for _ in range(attempts):
       if self.get_user(user_id) is not None:
           return True
       time.sleep(interval)
   return False
   ```

### Conventions
7. `api_client.py:6,7,8,13,25` · **camelCase names: `userClient`, `baseUrl`**
   PEP 8: classes are `PascalCase`, while attributes, parameters and variables are `snake_case`. Readers and linters (ruff `N801`/`N803`) will flag these straight away.
   Fix: `class UserClient`, `base_url` (the parameter and `self.base_url`).

8. `api_client.py:11,30` · **Parameter `id` shadows the builtin `id()`**
   Inside these methods `id(...)` now means the argument, which confuses readers and breaks if anyone later needs the builtin there (ruff `A002`).
   Fix: `user_id`.

9. `api_client.py:7,11,20,30` · **Missing type hints**
   `__init__` has no annotations and no `-> None`, `id` and `tags` are untyped, and `wait_for_user` has no return type. Unannotated parameters are `Any` to mypy/pyright, so a call like `get_user({"id": 1})` goes unchecked.
   Fix: `def __init__(self, base_url: str, token: str | None = None) -> None:`, `user_id: int` (or `str`, whichever your IDs are), and `def wait_for_user(self, user_id: int) -> bool:`.

10. `api_client.py:2,11,20` · **Old `typing` spellings: `Optional`, `List`, `Dict`**
    Since 3.9/3.10 the builtins and `|` are the standard (PEP 585/604). The `typing` aliases are deprecated, and a bare `Dict` means `Dict[Any, Any]`, so the value type is lost.
    Fix: `-> dict[str, Any] | None`, `names: list[str]`, `-> list[dict[str, Any]]`, and keep only `from typing import Any`. If the user shape is known, a `TypedDict` or pydantic model `User` gives better hints than `dict[str, Any]`.

11. `api_client.py:13,25` · **Module-level `httpx.get`/`httpx.post` and string-built URLs**
    Each call opens a throwaway client, so no connection is reused, and the base URL, headers and timeout get repeated by hand at every call site (they already disagree: see #4). `self.baseUrl + "/users/" + str(id)` also produces `//users/1` when the base URL ends in `/`.
    Fix: create one `httpx.Client(base_url=base_url, headers=headers, timeout=10.0)` in `__init__` and call `self._client.get(f"/users/{user_id}")`. Give the class a `close()`, or `__enter__`/`__exit__`, so callers can use `with UserClient(...) as client:`.

12. `api_client.py:14` · **Magic status code `200`**
    A bare number makes the reader recall what it means, and it's easy to mistype. The checklist rule is named constants for status codes.
    Fix: `httpx.codes.OK`, or let `raise_for_status()` from #2 replace the check.

13. `api_client.py:26,33` · **`== True` and `!= None`**
    Compare to `None` with `is`/`is not` (PEP 8; `!=` calls `__ne__`, which a class can override), and test booleans by truthiness, not `== True`.
    Fix: `if user["active"]:` and `if self.get_user(user_id) is not None:`.

14. `api_client.py:22,24` · **`for i in range(len(names))` to index the list**
    The index is only used for `names[i]`. Python iterates over values directly, like `for...of` in TS.
    Fix: `for name in names:` and use `name`.

15. `api_client.py:17` · **`print()` and `+` concatenation in library code**
    `print` can't be filtered, levelled or routed by the caller, and it ends up in test output.
    Fix: `logger = logging.getLogger(__name__)` at module level, then `logger.warning("Could not get user %s", user_id)` (lazy `%s`, not an f-string). This only matters if you keep a handler after #2.

16. `api_client.py:1-3` · **Imports: two on one line, unused `os`, no group separation**
    PEP 8 wants one `import x` per line and a blank line between the stdlib and third-party groups. `os` is never used, and `json` becomes unused once #4 switches to `json=`.
    Fix: delete `os` (and `json` after #4), then `from typing import Any`, a blank line, `import httpx`. `ruff check --select I,F401 --fix` does it.

17. `api_client.py:1,6,11,20,30` · **No docstrings**
    The module, the class and the three public methods have none (PEP 257). That matters most for the things the signature can't say: what `None` from `get_user` means, and that `create_users` adds a `"bulk"` tag and filters on `active`.
    Fix: e.g. `"""Return the user with this ID, or None if it does not exist."""`.

18. `api_client.py` · **None of this logic has a test**
    No test in the project covers the client. A test that calls `create_users` twice would have caught #1, and one that builds the client without a token would have caught #3.
    Fix: inject a transport (`httpx.Client(transport=httpx.MockTransport(handler))`) so pytest can assert on the exact requests sent, without a real server.

### Nits
19. `api_client.py:31` · **Comment `# loop` restates the code**
    It tells the reader nothing the `for` doesn't. Delete it, or say why it retries (e.g. "user creation is eventually consistent").

20. `api_client.py:13,25,26,27` · **Single-letter `r`**
    `response` (or `resp`) reads better and is searchable.

21. `api_client.py:13` · **Line is 100 characters (limit 88)**
    Fix: `ruff format`, which will also normalise the rest of the file.

Reply `fix all`, `fix defects` or `fix 1, 4, 7` and I'll apply them.
