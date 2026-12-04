"""Links tests to Jira issues and collects results per issue (your TS custom reporter).

    @pytest.mark.jira("SHOP-101")
    def test_something(): ...

    pytest --jira-results reports/jira-results.json

Two outputs:
- JUnit XML: each test gets a <property name="jira" value="SHOP-101"/>. Xray and Zephyr can import
  JUnit files with these properties, which often makes a custom upload unnecessary.
- --jira-results: a JSON summary per issue, the payload you'd send to a test management API.

Works with pytest-xdist: workers send their reports to the main process, which writes the file.
"""
import json
from pathlib import Path

import pytest

# Collected in the main process (pytest_runtest_logreport has no access to config, hence module level).
_results: list[dict] = []


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--jira-results", metavar="PATH", default=None, help="write test results per Jira issue to this JSON file")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "jira(*keys): link the test to one or more Jira issues")


def pytest_runtest_setup(item: pytest.Item) -> None:
    # user_properties travel with the test report, also from xdist workers, and end up in JUnit XML.
    for marker in item.iter_markers("jira"):
        for key in marker.args:
            item.user_properties.append(("jira", key))


def _outcome(report: pytest.TestReport) -> str | None:
    """One final outcome per test, from its setup/call/teardown reports."""
    if hasattr(report, "wasxfail"):
        return "xpassed" if report.passed else "xfailed"
    if report.when == "call":
        return report.outcome  # passed / failed / skipped
    if report.failed:
        return "error"  # a fixture failed in setup or teardown
    if report.skipped:
        return "skipped"
    return None


@pytest.hookimpl(trylast=True)
def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    keys = [value for name, value in report.user_properties if name == "jira"]
    outcome = _outcome(report)
    if keys and outcome:
        _results.append({"test": report.nodeid, "keys": keys, "outcome": outcome, "duration_s": round(report.duration, 3)})


def pytest_sessionfinish(session: pytest.Session) -> None:
    config = session.config
    path = config.getoption("--jira-results")
    if not path or hasattr(config, "workerinput"):  # only the main process writes the file
        return

    # The last outcome of a test wins: a call failure is replaced by a teardown error, for example.
    by_test: dict[str, dict] = {}
    for result in _results:
        by_test[result["test"]] = result

    issues: dict[str, list[dict]] = {}
    for result in by_test.values():
        for key in result["keys"]:
            issues.setdefault(key, []).append({k: v for k, v in result.items() if k != "keys"})

    summary = {
        key: {"status": "FAILED" if any(t["outcome"] in ("failed", "error", "xpassed") for t in tests) else "PASSED", "tests": tests}
        for key, tests in sorted(issues.items())
    }
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    # TODO(you): send `summary` to your test management tool here (e.g. Xray's import API).
