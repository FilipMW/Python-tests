# Test code checklist

For `test_*.py`, `*_test.py`, `conftest.py`, fixtures, builders/factories, page objects and
locustfiles. Apply `python.md` too — test code is code.

## Contents

1. Test design and naming
2. Assertions
3. Fixtures
4. Test data
5. Flakiness and isolation
6. Parametrize, markers, skips
7. API tests
8. Playwright (pytest-playwright)
9. Locust

## 1. Test design and naming

- Name says behaviour and condition: `test_checkout_with_declined_card_returns_402`, not
  `test_checkout2`, `test_1`, `test_it_works`. The name is the failure message in CI.
- One behaviour per test. Several unrelated assert groups (create, then update, then delete)
  → split, or it's a journey and should be named and marked as one.
- Arrange / Act / Assert visible, separated by a blank line. Act is usually one line.
- No logic in tests: `if`, `for` over cases, `try/except` → parametrize, a fixture, or a
  helper. A test with branches can silently take the branch that asserts nothing.
- A test that cannot fail (no assert, assert on a constant, assert inside a loop over an empty
  list) → defect.
- No test depends on another test's side effects or on run order.
- Tests in classes only for grouping; no `__init__`; no shared state via class attributes.
- Return type `-> None`; tests don't return values (pytest warns).
- New logic in the change (branches, rules, calculations) with no test covering it: one finding
  naming the cases that need a test. Don't write the tests in the review.

## 2. Assertions

- Plain `assert` with comparison; pytest's assertion rewriting prints both sides, so a message
  is only needed to add intent the values don't show (e.g. which item of a loop). Don't flag a
  missing message on a simple `==`.
- Assert the specific value, not truthiness: `assert user.email == expected` beats
  `assert user.email`; `assert resp.json()["items"] == []` beats `assert not items` when `None`
  would also be wrong.
- `pytest.raises(SomeError, match="regex")` — always narrow the type, usually match the message.
  Never `try: ...; assert False except: pass`.
- Floats: `pytest.approx`. Order-insensitive collections: compare `set`s or sorted lists.
- Status checks: check status before body, and include the body so the failure is diagnosable:
  `assert resp.status_code == HTTPStatus.CREATED, resp.text`.
- Prefer one logical assertion per concept; a custom assertion helper when the same 3+
  asserts repeat across tests.
- `assert x == True` / `== None` → `assert x is True` / `is None` (python.md §8).

## 3. Fixtures

- Scope matches cost and safety: expensive, read-only things (`session`/`module`); anything a
  test mutates is `function`-scoped. A wider-scoped fixture returning a mutable object that tests
  modify → defect (order-dependent tests).
- Teardown with `yield` (code after `yield` runs even if the test fails), not `request.addfinalizer`
  unless needed; never rely on the test to clean up.
- Fixtures provide state; they don't assert (a failure there reports as an error, not a fail).
- Shared fixtures live in `conftest.py` or a plugin; don't `from conftest import ...` or import
  fixtures into test modules (shadowing, F811 lint noise).
- `autouse=True` only for truly global setup; it hides dependencies.
- Factory fixtures (`def make_user(**overrides)`) when tests need variations, instead of many
  near-identical fixtures.
- Fixture names are nouns for what they give (`admin_client`), not verbs (`setup_admin`).
- TS: `@pytest.fixture` ≈ Playwright's `test.extend({...})`; `yield` ≈ the `await use(x)` call.

## 4. Test data

- Built by builders/factories with sensible defaults and explicit overrides for the field the
  test is about — so the reader sees what matters.
- Unique values for anything with a uniqueness constraint (email, username, slug): Faker or
  `uuid4`. Hard-coded `"test@example.com"` collides under `pytest -n auto` and on reruns → defect.
- No magic literals whose meaning is hidden (`"4000000000000002"`) — use a named constant
  (`DECLINED_CARD`).
- Don't depend on pre-existing data in a shared environment unless the test creates it.
- Faker: seed it (`Faker.seed()` / pytest-randomly) or accept randomness consciously; log the
  generated values used in failures.

## 5. Flakiness and isolation

- `time.sleep(n)` → defect. Poll for the condition with a timeout (a small `wait_until` helper,
  `tenacity`), or Playwright's auto-waiting `expect`.
- Wall-clock dependence (`datetime.now()` compared to fixed values, tests around midnight) →
  freeze time or inject a clock.
- Shared mutable module globals across tests → defect.
- Tests must pass in any order and in parallel (`pytest -n auto`, `-p randomly`).
- Network calls to third parties in unit/component tests → stub them.
- Environment-specific values (URLs, ports, credentials) hard-coded in tests → settings/fixtures.

## 6. Parametrize, markers, skips

- Repeated near-identical tests → `@pytest.mark.parametrize`. Give readable `ids=` (or
  `pytest.param(..., id="declined-card")`) so failures say which case.
  TS: ≈ `test.each` / a `for` loop generating `test()`s.
- Markers are registered in config (`--strict-markers` makes typos an error); use the project's
  existing marker names.
- `skip`/`skipif` always with `reason=`. `xfail` with `reason=` and `strict=True`, so an
  unexpected pass is noticed.
- No permanently skipped tests without a ticket reference.

## 7. API tests

- Go through the project's API client/objects, not raw `httpx.get(url)` in the test body.
- Status codes as `HTTPStatus.CREATED`, not `201`.
- Validate response shape through the generated models (`Model.model_validate(resp.json())`)
  rather than many `["key"]["key"]` lookups.
- Check the status code before touching `resp.json()`; otherwise a 500 HTML page fails with a
  confusing `JSONDecodeError`.
- Clean up created resources (fixture teardown) or use isolated data.

## 8. Playwright (pytest-playwright)

- `assert page.locator(x).is_visible()` / `.text_content() == ...` → defect: it reads once, no
  waiting, flaky. Use `expect(locator).to_be_visible()` / `to_have_text(...)`, which retry.
  (Same rule as `await expect(locator).toBeVisible()` in TS.)
- Locators by role/label/test id (`get_by_role("button", name="Sign in")`, `get_by_test_id`)
  rather than CSS/XPath chains tied to layout.
- No `page.wait_for_timeout(ms)` (it's `sleep`).
- `page.goto("/path")` relative to `base_url`, not full hard-coded URLs.
- Page objects expose user intents (`login(user)`), contain no assertions except in clearly
  named `expect_*` helpers.
- Sync API in sync tests; don't mix `async` Playwright into pytest without the async plugin.

## 9. Locust

- `@task(weight)` methods named for the user action; `wait_time` set explicitly.
- URLs with IDs → pass `name="/articles/[slug]"` so stats group, instead of one row per ID.
- Checking responses: `with self.client.get(..., catch_response=True) as resp:` and
  `resp.failure(...)`/`resp.success()`; a bare request only fails on status ≥ 400 and connection
  errors.
- Login/setup in `on_start`, not in every task. Think time goes in `wait_time`, not
  `time.sleep` inside tasks: Locust's gevent patching keeps a sleep from blocking other users,
  but it hides the pacing inside task code.
- Shared test data across users must be safe under concurrency.
