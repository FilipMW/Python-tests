"""k6-style thresholds for Locust.

k6 has `thresholds: { http_req_duration: ['p(95)<500'] }` built in. Locust doesn't,
so this module adds command-line options and sets a non-zero exit code when a limit is
exceeded. A non-zero exit code is what fails the Jenkins stage.

Import it in a locustfile:   from perf import thresholds  # noqa: F401
Then run with, for example:  --p95-ms 300 --max-fail-ratio 0.01

What the limits are checked against depends on the scenario (perf/scenarios.py):
  no scenario, or load   the whole run
  stress                 the "recovery" stage; every stage is also checked, to name the breaking point
"""
import logging

from locust import events
from locust.env import Environment

from perf import scenarios
from perf.helpers.stats import Metrics

log = logging.getLogger("thresholds")


@events.init_command_line_parser.add_listener
def _add_arguments(parser) -> None:
    group = parser.add_argument_group("Thresholds (fail the run when exceeded)")
    group.add_argument("--p95-ms", type=float, default=0, help="Max 95th percentile response time, ms (0 = off)")
    group.add_argument("--p99-ms", type=float, default=0, help="Max 99th percentile response time, ms (0 = off)")
    group.add_argument("--max-fail-ratio", type=float, default=-1, help="Max ratio of failed requests, 0..1 (-1 = off)")
    group.add_argument("--min-rps", type=float, default=0, help="Min average requests per second (0 = off)")


def evaluate(m: Metrics, opts) -> list[tuple[str, float, float, bool]]:
    """(name, actual, limit, passed) for every threshold that was given."""
    results = []
    if opts.p95_ms:
        results.append(("p95 ms", m.p95_ms, opts.p95_ms, m.p95_ms <= opts.p95_ms))
    if opts.p99_ms:
        results.append(("p99 ms", m.p99_ms, opts.p99_ms, m.p99_ms <= opts.p99_ms))
    if opts.max_fail_ratio >= 0:
        results.append(("fail ratio", m.fail_ratio, opts.max_fail_ratio, m.fail_ratio <= opts.max_fail_ratio))
    if opts.min_rps:
        results.append(("avg rps", m.rps, opts.min_rps, m.rps >= opts.min_rps))
    return results


@events.quitting.add_listener
def _check_thresholds(environment: Environment, **_kwargs) -> None:
    opts = environment.parsed_options
    total = environment.stats.total
    if opts is None or total.num_requests == 0:
        return

    scenario = scenarios.ACTIVE
    if scenario:
        scenarios.print_stage_table()
        broken = [name for name, w in scenarios.windows.items() if not all(p for *_, p in evaluate(w.metrics(), opts))]
        log.info("breaking point: %s", f"stage {broken[0]!r}" if broken else "none, every stage met the thresholds")

    if scenario and scenario.gate_stage:
        window = scenarios.windows.get(scenario.gate_stage)
        if window is None:
            log.error("the run ended before the %r stage, so there is nothing to check", scenario.gate_stage)
            environment.process_exit_code = 1
            return
        measured, label = window.metrics(), f"stage {scenario.gate_stage!r}"
    else:
        measured = Metrics(
            requests=total.num_requests,
            p95_ms=total.get_response_time_percentile(0.95),
            p99_ms=total.get_response_time_percentile(0.99),
            fail_ratio=total.fail_ratio,
            rps=total.total_rps,
        )
        label = "whole run"

    results = evaluate(measured, opts)
    for name, actual, limit, passed in results:
        log.info("threshold %-10s actual=%-10.3f limit=%-10.3f %s (%s)", name, actual, limit, "PASS" if passed else "FAIL", label)

    if not results:
        return  # no thresholds given: keep Locust's default (exit 1 if any request failed)

    # Thresholds given: they decide the exit code, like in k6. A few failures allowed by
    # --max-fail-ratio shouldn't fail the build.
    if all(passed for *_, passed in results):
        environment.process_exit_code = 0
    else:
        log.error("One or more thresholds failed")
        environment.process_exit_code = 1
