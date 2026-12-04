"""Load profiles, chosen with PERF_SCENARIO (k6: `options.scenarios` with `stages`).

    $env:PERF_SCENARIO = "stress"
    uv run locust -f perf/journeys/realworld.py --host http://localhost:8000 --headless --p95-ms 500 --max-fail-ratio 0.01

A scenario is a list of stages, like k6's ramping-vus executor: each stage moves the user count
to its target over its duration. Targets are multiples of PERF_USERS (your normal load) and
durations are shares of PERF_DURATION (or the scenario's default), so the same two env vars
scale every scenario.

  load    ramp up to normal load, hold it, ramp down.
          Gate: the thresholds over the whole run.
  stress  step past normal load (1x, 2x, 3x, 4x), then back to 1x.
          Gate: the thresholds on the "recovery" stage only. Being slow at 4x is what a stress
          test is for; still being slow once the load is back to normal is the bug.
          The report also names the breaking point: the first stage that missed a threshold.

Without PERF_SCENARIO the shape is off and Locust's own -u / -r / -t apply.

A journey turns this on by importing ScenarioShape. Locust uses any LoadTestShape class it finds
in the locustfile, unless the class is abstract, and that's how PERF_SCENARIO switches it.
The per-stage statistics are kept per process: with --processes, run the shape without them.
"""
import re
from dataclasses import dataclass

from locust import LoadTestShape, events

from perf import config
from perf.helpers.stats import Window


@dataclass(frozen=True)
class Stage:
    name: str
    target: float  # users at the end of the stage, as a multiple of PERF_USERS
    share: float   # share of the scenario's duration


@dataclass(frozen=True)
class Scenario:
    name: str
    default_duration: str
    stages: tuple[Stage, ...]
    gate_stage: str | None = None  # check thresholds on this stage only; None = the whole run


SCENARIOS = {
    "load": Scenario(
        name="load",
        default_duration="1m",
        stages=(
            Stage("ramp-up", target=1, share=0.2),
            Stage("steady", target=1, share=0.7),
            Stage("ramp-down", target=0, share=0.1),
        ),
    ),
    "stress": Scenario(
        name="stress",
        default_duration="4m",
        gate_stage="recovery",
        stages=(
            Stage("ramp-up", target=1, share=0.10),
            Stage("1x", target=1, share=0.10),
            Stage("to 2x", target=2, share=0.05),
            Stage("2x", target=2, share=0.15),
            Stage("to 3x", target=3, share=0.05),
            Stage("3x", target=3, share=0.15),
            Stage("to 4x", target=4, share=0.05),
            Stage("4x", target=4, share=0.15),
            Stage("back to 1x", target=1, share=0.05),
            Stage("recovery", target=1, share=0.15),
        ),
    ),
}

if config.SCENARIO and config.SCENARIO not in SCENARIOS:
    raise SystemExit(f"PERF_SCENARIO={config.SCENARIO!r}: choose one of {', '.join(SCENARIOS)}")

ACTIVE: Scenario | None = SCENARIOS.get(config.SCENARIO or "")


def parse_duration(text: str) -> float:
    """'90s', '5m', '1h30m' -> seconds, the format of Locust's -t and k6's durations."""
    parts = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", text.strip())
    if not text.strip() or not parts:
        raise ValueError(f"not a duration: {text!r} (use e.g. 90s, 5m, 1h30m)")
    hours, minutes, seconds = (int(p or 0) for p in parts.groups())
    return hours * 3600 + minutes * 60 + seconds


# Statistics per stage, in the order the stages ran. Filled while the test runs.
windows: dict[str, Window] = {}
_current: list[Window] = []  # the window requests go to right now (a list, so it's a mutable global)


class ScenarioShape(LoadTestShape):
    abstract = ACTIVE is None  # not abstract -> Locust uses it

    def __init__(self) -> None:
        super().__init__()
        assert ACTIVE is not None
        total = parse_duration(config.DURATION or ACTIVE.default_duration)
        # (stage, users at the end, seconds) for each stage
        self.plan = [(s, round(s.target * config.USERS), s.share * total) for s in ACTIVE.stages]
        print(
            f"scenario {ACTIVE.name}: {config.USERS} users = 1x, {total:.0f}s: "
            + ", ".join(f"{s.name} {users}u/{secs:.0f}s" for s, users, secs in self.plan),
            flush=True,  # stdout is buffered when piped (Jenkins): without this, it shows up at the end
        )

    def tick(self) -> tuple[int, float] | None:
        run_time = self.get_run_time()
        start, previous_users = 0.0, 0
        for stage, users, seconds in self.plan:
            if run_time < start + seconds:
                self._enter(stage)
                # Spread the change over the whole stage, so ramps are linear, as in k6.
                spawn_rate = abs(users - previous_users) / seconds or 1
                return users, spawn_rate
            start, previous_users = start + seconds, users
        self._enter(None)
        return None  # the end: Locust stops the test

    def _enter(self, stage: Stage | None) -> None:
        if _current and stage is not None and windows.get(stage.name) is _current[0]:
            _current[0].max_users = max(_current[0].max_users, self.get_current_user_count())
            return
        if _current:
            _current.pop().close()
        if stage is not None:
            windows[stage.name] = Window(max_users=self.get_current_user_count())
            _current.append(windows[stage.name])


@events.request.add_listener
def _record(response_time: float, exception: BaseException | None, **_kwargs) -> None:
    if _current:
        _current[0].add(response_time, failed=exception is not None)


def print_stage_table() -> None:
    print(f"\n{'stage':<12} {'users':>5} {'requests':>9} {'rps':>7} {'p95 ms':>8} {'p99 ms':>8} {'fail %':>7}")
    for name, window in windows.items():
        m = window.metrics()
        print(f"{name:<12} {window.max_users:>5} {m.requests:>9} {m.rps:>7.1f} {m.p95_ms:>8.0f} {m.p99_ms:>8.0f} {m.fail_ratio:>7.2%}")
    print(flush=True)
