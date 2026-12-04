# TS/JS, Playwright and k6 → Python: checked differences

Each entry: what the TS side does, what Python does, and whether it is a **behaviour**
difference (bites at runtime) or a **spelling** difference (same idea, different syntax).
Use these wordings; they have been checked.

## Contents

1. Language behaviour
2. Types
3. Naming and style
4. Errors
5. Testing: Playwright Test → pytest
6. Playwright TS → Playwright Python
7. HTTP: Playwright `request` / fetch → httpx
8. Load testing: k6 → Locust

## 1. Language behaviour

- **Default arguments: behaviour.** JS evaluates a default (`tags = []`) on every call. Python
  evaluates it once, when the `def` runs, and every call shares that object. Mutable defaults
  (`[]`, `{}`, `set()`) leak between calls. Use `None` (then create inside) or an immutable
  default such as `()`.
- **Truthiness: behaviour.** In JS, `[]` and `{}` are truthy. In Python, empty containers
  (`[]`, `{}`, `set()`, `""`, `()`) and `0` are falsy, so `if not items:` means "empty". JS
  `if (!arr.length)` → Python `if not arr:`. But when `0` or `""` is valid and only `None` means
  "missing", use `is None`.
- **`null`/`undefined` vs `None`: behaviour.** Python has one "no value", `None`. Compare with
  `is None` / `is not None` (identity; `None` is a singleton). `== None` works but can be
  overridden by `__eq__`. Missing dict keys raise `KeyError` instead of giving `undefined`; use
  `d.get(key)` for "maybe missing".
- **`==`/`===` vs `==`/`is`: behaviour.** Python `==` is value equality with no type coercion
  (`1 == "1"` is `False`), so it's closer to `===`. `is` is identity (same object), not a
  stricter `==`. Never use `is` with numbers or strings.
- **`bool` is an `int`: behaviour.** `True == 1` and `True + True == 2`. `== True` can match `1`.
  Test truthiness (`if x:`) or identity (`is True`).
- **`in`: behaviour.** `x in list` checks membership (like `includes`). `x in dict` checks keys.
  `x in str` is a substring search, so `"VIP" in "NOTVIPX"` is `True`, the same trap as
  `"NOTVIPX".includes("VIP")`. A `str` passed where a list was expected still "works".
- **Numbers: behaviour.** Python `int` is arbitrary precision (no `Number.MAX_SAFE_INTEGER`).
  `/` always gives a float, `//` is floor division. Floats are the same IEEE doubles as JS
  `number`, so `0.1 + 0.2 != 0.3` in both. Python ships `decimal.Decimal` for money (JS needs a
  library). `round()` rounds halves to even (`round(0.5) == 0`, `round(2.5) == 2`), unlike
  `Math.round` (always up). `round(2.675, 2) == 2.67` is float representation.
- **Loops: spelling.** Python `for x in xs` is `for...of`. There is no C-style loop; use
  `enumerate(xs)` for index + value and `range(n)` for counting. `for k in d` iterates keys
  (like `for...in` over an object, but on a real dict).
- **Comprehensions: spelling.** `[f(x) for x in xs if p(x)]` ≈ `xs.filter(p).map(f)`.
- **Strings: spelling.** f-strings `f"{a}/{b}"` ≈ template literals `` `${a}/${b}` ``. Strings
  are immutable in both. `"".join(parts)` ≈ `parts.join("")`, called on the separator.
- **Scope and closures: behaviour.** Python has function scope, not block scope: a variable set
  inside `if`/`for` is visible after it. Closures bind late: lambdas made in a loop all see the
  last value (as with `var` in JS, not `let`). Assigning to an outer variable needs `nonlocal` /
  `global`.
- **Objects vs dicts: behaviour.** A dict is not an object: `d.key` doesn't work, use `d["key"]`.
  For structured data use a `dataclass`, `TypedDict` or pydantic model rather than a dict
  passed around.
- **Spread: spelling.** `{...a, ...b}` → `{**a, **b}` or `a | b`. `[...a, ...b]` → `[*a, *b]`.
  Destructuring: `const [first, ...rest] = xs` → `first, *rest = xs`.
- **Truthy `or` defaults: behaviour.** `x or default` treats `0`, `""` and `[]` as missing, like
  JS `||`. Python has no `??`. Write `default if x is None else x`.
- **Imports: behaviour.** Importing a module runs it once and caches it, much like ES modules,
  but there's no `export`: every top-level name is importable, and a leading `_` marks it
  private by convention. `from x import *` is discouraged.
- **Async: behaviour.** Python code is synchronous unless written with `async`/`await` and run in
  an event loop. pytest-playwright's default `page` fixture uses the **sync** API, so there is
  no `await` anywhere in those tests.

## 2. Types

- **Not checked at runtime: behaviour.** Python ignores type hints when running. mypy or pyright
  is your `tsc`. A function with no annotations is skipped by mypy by default, like implicit
  `any` everywhere.
- **Unions and optionals: spelling.** `string | null` → `str | None`. `Optional[X]` is the older
  spelling. `string[]` → `list[str]`, `Record<string, number>` → `dict[str, int]`,
  `readonly string[]` → `Sequence[str]`.
- **interface: spelling, partly behaviour.** A TS `interface` for JSON → `TypedDict` (type-only,
  like an interface). For structural "anything with these methods" → `Protocol`. pydantic models
  validate at runtime (≈ zod). A `dataclass` is a real class with a generated `__init__`.
- **Literal types and enums: spelling.** `'a' | 'b'` → `Literal["a", "b"]`. TS `enum` →
  `enum.Enum` / `StrEnum`.
- **No `private`: behaviour.** Python has no access modifiers. A leading `_` is the convention.
  (TS `private` is erased at runtime too, so it's closer than it looks.)

## 3. Naming and style

- **Case: spelling.** camelCase → snake_case for functions, variables, parameters, attributes,
  modules. PascalCase for classes is the same. UPPER_SNAKE for constants.
- **Formatter/linter: spelling.** Prettier + ESLint → `ruff format` + `ruff check` (one tool).
- **Docstrings: behaviour.** JSDoc is a comment. A docstring is a real string stored on the
  object (`help(obj)`, `obj.__doc__`) and shown by editors.

## 4. Errors

- **Bare `except:`: behaviour.** It catches everything derived from `BaseException`, including
  `KeyboardInterrupt` (Ctrl+C) and `SystemExit`. Node has nothing comparable to catch, so
  `catch (e) {}` is less dangerous than `except:`.
- **`except Exception` swallows assertions: behaviour.** `AssertionError` is an `Exception`, so
  `try: ...; assert False / except Exception: pass` can never fail. Jest's `fail()` inside `try`
  has the same hole. Use `pytest.raises`.
- **Typed catch: behaviour.** Python catches by class (`except httpx.HTTPError as err:`), which
  TS can't do without `instanceof` checks. Catch the narrowest class.
- **Chaining: spelling.** `throw new Error(msg, { cause })` → `raise NewError(msg) from err`.
- **`assert` in app code: behaviour.** `python -O` removes `assert` statements. Raise in library
  code; `assert` is for tests.

## 5. Testing: Playwright Test → pytest

- **Fixtures: spelling with differences.** `test.extend({ name: async ({}, use) => {...} })` →
  `@pytest.fixture def name(): ...`. Code after `await use(x)` → code after `yield x` (runs even
  when the test fails). Fixtures are injected **by parameter name**, and they live in
  `conftest.py` with no import needed.
- **Scope: behaviour.** Playwright fixtures are per test by default, with `{ scope: 'worker' }`
  as the opt-in. pytest is the same (function scope by default), with `module`, `class`,
  `session` as opt-ins. A `module`/`session` fixture returning a mutable object is shared by
  every test in that scope. There is no per-worker isolation for it inside one process.
- **Assertions: behaviour.** `expect(x).toBe(y)` → plain `assert x == y`. pytest rewrites
  `assert` to print both sides, so no matcher library is needed. `toEqual` deep equality is
  plain `==` on dicts/lists. `toThrow` → `with pytest.raises(Err, match="..."):`.
  `toBeCloseTo` → `pytest.approx`.
- **Data-driven tests: spelling.** `test.each` / a loop generating `test()` →
  `@pytest.mark.parametrize("a, expected", [...])`, and `pytest.param(..., id="name")` for the
  title.
- **Tags and grep: spelling.** `test('x @smoke')` + `--grep @smoke` → `@pytest.mark.smoke` +
  `-m smoke`. Markers must be registered when `--strict-markers` is on.
- **Hooks: spelling.** `beforeEach`/`afterEach` → a fixture with `yield` (autouse only if it
  applies to every test). `beforeAll` → a wider-scoped fixture.
- **Parallelism: behaviour.** Playwright `workers` → pytest-xdist `-n auto`. Each xdist worker
  is a separate process, and session fixtures run once **per worker**. Hard-coded unique data
  (emails, usernames) collides across workers just as it does across Playwright workers.
- **Retries and skips: spelling.** `test.skip(cond, reason)` → `@pytest.mark.skipif(cond,
  reason=...)`. `test.fail()` → `@pytest.mark.xfail(strict=True)`. Retries need the
  `pytest-rerunfailures` plugin.
- **Polling: behaviour.** `expect.poll()` / `toPass()` have no built-in pytest equivalent. Write
  a small deadline loop with `time.monotonic()` and a `time.sleep(interval)`, or use `tenacity`.

## 6. Playwright TS → Playwright Python

- **Sync API: behaviour.** No `await`. `await page.click()` → `page.click()`. Because nothing is
  awaited, a non-retrying read looks just like a retrying one, so watch which API you call.
- **Web-first assertions: spelling.** `await expect(locator).toHaveText("x")` →
  `expect(locator).to_have_text("x")` (import `expect` from `playwright.sync_api`). Same
  auto-waiting.
- **One-shot reads: same trap.** `assert locator.is_visible()` ≈ `expect(await
  locator.isVisible()).toBe(true)`: it reads once and never retries.
- **Names: spelling.** `getByRole` → `get_by_role`, `toBeVisible` → `to_be_visible`,
  `textContent` → `text_content`, `baseURL` → `base_url` (`--base-url` on the pytest command line).
- **Config: behaviour.** There is no `playwright.config.ts`. Browser, headed mode, base URL and
  tracing are pytest CLI options (`--browser`, `--headed`, `--base-url`, `--tracing`) set in
  `addopts`, plus fixture overrides in `conftest.py`.

## 7. HTTP: Playwright `request` / fetch → httpx

- **Client: spelling.** `request.newContext({ baseURL, extraHTTPHeaders })` →
  `httpx.Client(base_url=..., headers=..., timeout=...)`, closed with `with` or `.close()`
  (≈ `dispose()`).
- **JSON body: behaviour.** Playwright `data: {...}` → httpx `json={...}`, which sets
  `Content-Type: application/json`. `content=json.dumps(...)` sends no content type, like
  `fetch` with `body: JSON.stringify(x)` and no header.
- **Errors: same idea.** Neither throws on 4xx/5xx by default. `response.ok()` →
  `response.is_success`. `response.raise_for_status()` raises `httpx.HTTPStatusError`.
- **URL joining: behaviour.** httpx appends the request path to `base_url` (`http://x/api` +
  `/users` → `http://x/api/users`). Playwright resolves it like a URL, where a leading `/`
  replaces the base path.
- **Timeouts: behaviour.** httpx defaults to 5 s. Playwright's request default is 30 s.

## 8. Load testing: k6 → Locust

- **Virtual users: spelling.** k6 `export default function` per VU iteration → Locust
  `HttpUser` with `@task` methods. `vus` / `stages` → `-u` / `-r`, or a `LoadTestShape` class.
- **Think time: spelling.** k6 `sleep(1)` at the end of the iteration → Locust `wait_time =
  between(1, 2)` on the user class, applied between tasks. Locust monkey-patches `time.sleep`
  through gevent, so a sleep inside a task doesn't block other users, but it hides the pacing
  inside task code. Keep think time in `wait_time`.
- **Checks: behaviour.** k6 `check(res, {...})` records a pass rate without failing the request.
  Locust marks a request failed only on connection errors or status ≥ 400, unless you use
  `with self.client.get(..., catch_response=True) as resp:` and call `resp.failure(...)`.
- **Grouping URLs: spelling.** k6 `tags: { name: 'x' }` → Locust `name="/articles/[slug]"` on the
  request.
- **Setup: spelling.** k6 `setup()` → `on_start` on the user (per user) or the `test_start`
  event (once per run).
- **Thresholds: behaviour.** k6 `thresholds` fail the run. Locust has none built in. Check stats
  in a `quitting` event listener and set `environment.process_exit_code`.
