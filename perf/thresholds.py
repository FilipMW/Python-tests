"""k6-style thresholds for Locust.

k6 has `thresholds: { http_req_duration: ['p(95)<500'] }` built in. Locust doesn't,
so this module adds command-line options and sets a non-zero exit code when a limit is
exceeded. A non-zero exit code is what fails the Jenkins stage.

Import it in a locustfile:   from perf import thresholds  # noqa: F401
Then run with, for example:  --p95-ms 300 --max-fail-ratio 0.01
"""
import logging

from locust import events
from locust.env import Environment

log = logging.getLogger("thresholds")


@events.init_command_line_parser.add_listener
def _add_arguments(parser) -> None:
    group = parser.add_argument_group("Thresholds (fail the run when exceeded)")
    group.add_argument("--p95-ms", type=float, default=0, help="Max 95th percentile response time, ms (0 = off)")
    group.add_argument("--p99-ms", type=float, default=0, help="Max 99th percentile response time, ms (0 = off)")
    group.add_argument("--max-fail-ratio", type=float, default=-1, help="Max ratio of failed requests, 0..1 (-1 = off)")
    group.add_argument("--min-rps", type=float, default=0, help="Min average requests per second (0 = off)")


@events.quitting.add_listener
def _check_thresholds(environment: Environment, **_kwargs) -> None:
    opts = environment.parsed_options
    total = environment.stats.total
    if opts is None or total.num_requests == 0:
        return

    results: list[tuple[str, float, float, bool]] = []  # (name, actual, limit, passed)
    if opts.p95_ms:
        actual = total.get_response_time_percentile(0.95)
        results.append(("p95 ms", actual, opts.p95_ms, actual <= opts.p95_ms))
    if opts.p99_ms:
        actual = total.get_response_time_percentile(0.99)
        results.append(("p99 ms", actual, opts.p99_ms, actual <= opts.p99_ms))
    if opts.max_fail_ratio >= 0:
        results.append(("fail ratio", total.fail_ratio, opts.max_fail_ratio, total.fail_ratio <= opts.max_fail_ratio))
    if opts.min_rps:
        results.append(("avg rps", total.total_rps, opts.min_rps, total.total_rps >= opts.min_rps))

    for name, actual, limit, passed in results:
        log.info("threshold %-10s actual=%-10.3f limit=%-10.3f %s", name, actual, limit, "PASS" if passed else "FAIL")

    if not results:
        return  # no thresholds given: keep Locust's default (exit 1 if any request failed)

    # Thresholds given: they decide the exit code, like in k6. A few failures allowed by
    # --max-fail-ratio shouldn't fail the build.
    if all(passed for *_, passed in results):
        environment.process_exit_code = 0
    else:
        log.error("One or more thresholds failed")
        environment.process_exit_code = 1
