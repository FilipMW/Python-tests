# QA playground: pytest, Playwright, Locust and Jenkins

A practice project for functional and performance testing in Python, run by a local Jenkins.

| What | Where |
|---|---|
| App under test: RealWorld "Conduit" (FastAPI + React + Postgres) | `apps/realworld/` |
| A small service with latency and failures you control | `apps/perf-lab/` |
| API tests (pytest + httpx) | `tests/api/` |
| UI tests (pytest-playwright, Page Object Model) | `tests/ui/` |
| Shared fixtures, API client, data factories | `tests/conftest.py`, `tests/support/` |
| Load tests (Locust) with k6-style thresholds | `perf/` |
| Pipeline | `Jenkinsfile` |
| Local Jenkins (Docker, configured as code) | `jenkins/` |

## Quick start

Needs Docker Desktop, Git and [uv](https://docs.astral.sh/uv/). uv installs Python 3.13 itself.

```powershell
bash scripts/setup-apps.sh            # clone the RealWorld apps at pinned commits
docker compose up -d --build --wait   # start everything under test
uv sync                               # create .venv with all dependencies
uv run playwright install chromium
```

| Service | URL |
|---|---|
| RealWorld UI | http://localhost:4100 |
| RealWorld API | http://localhost:8000/api (docs: http://localhost:8000/docs) |
| perf-lab | http://localhost:8001 (docs: http://localhost:8001/docs) |

Stop with `docker compose down -v` (`-v` also wipes the database).

## Functional tests

```powershell
uv run pytest                           # everything
uv run pytest -n auto                   # in parallel (pytest-xdist)
uv run pytest -m smoke                  # only @pytest.mark.smoke
uv run pytest -m "not ui"               # skip browser tests
uv run pytest tests/ui --headed --slowmo 300
uv run pytest tests/ui --tracing retain-on-failure   # then: uv run playwright show-trace test-results/.../trace.zip
uv run pytest -k login -v               # by name
uv run pytest --html=reports/report.html --self-contained-html
```

If you know Playwright Test in TS:

| Playwright Test (TS) | Here |
|---|---|
| `test.extend({...})` fixtures | `@pytest.fixture` in `conftest.py`; a test requests one by naming it as an argument |
| `await use(x)` | `yield x` (code after it is teardown) |
| `playwright.config.ts` | `[tool.pytest.ini_options]` in `pyproject.toml`, plus CLI flags (`--base-url`, `--browser`, `--headed`) |
| `workers: 4` | `-n 4` |
| `storageState` login | the `logged_in_page` fixture in `tests/ui/conftest.py` |
| `page.waitForResponse` | `with page.expect_response(...) as info:` (see `EditorPage.publish_article`) |
| `test.fail()` | `@pytest.mark.xfail(strict=True)` |

### Known bugs in the app under test

The suite found two real bugs in the upstream app. They're recorded as **strict xfails**: they show as `XFAIL` while the bug exists, and the run fails with `XPASS(strict)` once a bug is fixed, which tells you to remove the marker.

1. **Profile pages are blank.** The route `/@:username` uses a partial dynamic segment, which React Router v6 doesn't match.
2. **A wrong password blanks the login page.** The backend returns `{"errors": [...]}` instead of the spec's `{"errors": {"body": [...]}}`, and the frontend crashes on it. That makes it a contract bug between the two services.

See `tests/ui/test_known_bugs.py` and `test_login_error_body_follows_spec` in `tests/api/test_users.py`.

## Performance tests

```powershell
# perf-lab: you inject the latency, so you know what Locust should report
uv run locust -f perf/perflab_locustfile.py --host http://localhost:8001 --headless -u 50 -r 10 -t 30s --p95-ms 400 --max-fail-ratio 0.05

# RealWorld: a mixed reader/writer user journey
uv run locust -f perf/realworld_locustfile.py --host http://localhost:8000 --headless -u 20 -r 5 -t 1m --p95-ms 500 --max-fail-ratio 0.01

# web UI with live charts: drop --headless and open http://localhost:8089
uv run locust -f perf/realworld_locustfile.py --host http://localhost:8000
```

Add `--html reports/perf.html --csv reports/perf` to save results.

If you know k6:

| k6 | Locust |
|---|---|
| `export default function` | `@task` methods on a `FastHttpUser` class (`@task(5)` = weight) |
| VUs, `stages` | `-u` users, `-r` spawn rate per second, or a `LoadTestShape` class |
| `sleep()` | `wait_time = between(1, 3)` |
| `check()` | `with self.client.get(..., catch_response=True) as r: r.failure("...")` |
| tags / `name` | `name="/api/articles/[slug]"` groups URLs into one stats row |
| `setup()` per VU | `on_start` |
| `thresholds` | not built in; `perf/thresholds.py` adds `--p95-ms`, `--p99-ms`, `--max-fail-ratio`, `--min-rps` |

Locust runs on gevent (cooperative multitasking), so one process uses only one CPU core. For more load, use `--processes -1`.

## Jenkins

```powershell
docker compose -f jenkins/docker-compose.yml up -d --build
```

Open http://localhost:8080 and log in as `admin` / `admin` (set `JENKINS_ADMIN_PASSWORD` to change the password). Jenkins starts already configured from `jenkins/casc.yaml`, with the `qa-playground` job defined. Use **Build with Parameters**.

The job clones this repo from a read-only mount, so **it builds only committed changes**.

What the pipeline does:

1. **Setup:** clones the apps, runs `uv sync --frozen`, installs Chromium (cached between builds).
2. **Start apps:** starts the stack on a Docker network for this build only, with no host ports, so it doesn't clash with your local stack. The Jenkins container joins that network.
3. **Functional tests:** API and UI suites in parallel. Failed tests mark the build **UNSTABLE** (yellow).
4. **Performance:** Locust with thresholds. A missed threshold **fails** the build (red).
5. **post:** JUnit results, archived artifacts (traces and screenshots), HTML reports, then the stack is torn down.

## Exercises

1. Make perf-lab fail a threshold on purpose (`?ms=600`), and check that the build turns red.
2. Run perf-lab's `/cpu` endpoint under load, raise `--workers` in `apps/perf-lab/Dockerfile`, and compare throughput.
3. Add API tests for updating an article, `PUT /api/articles/{slug}` (only the author may do it).
4. Add a UI test for the settings page with a new page object.
5. Replace the `logged_in_page` fixture with Playwright's `storage_state` through `browser_context_args`.
6. Add a `LoadTestShape` for a spike test (ramp to 100 users, hold, drop).
7. Add a nightly trigger to the Jenkinsfile: `triggers { cron('H 2 * * *') }`.
