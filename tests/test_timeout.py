import signal
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from types import FrameType

import pytest

from solvecheck import (
    DEFAULT_TIMEOUT_SECONDS,
    Checker,
    Claim,
    IndependenceClass,
    Outcome,
    Problem,
    SymbolicEquivalence,
    Verdict,
    WithTimeout,
)

HAS_ALARM = hasattr(signal, "SIGALRM")
needs_alarm = pytest.mark.skipif(not HAS_ALARM, reason="needs SIGALRM")

LIMIT = 0.2
# Room for a loaded CI machine to notice the limit. A check that ignores the
# limit runs for GIVE_UP seconds, so the two cannot be confused.
SLACK = 1.0
GIVE_UP = 30.0
# Timers may be a hair coarse. Anything well short of the limit is a real bug.
EARLIEST = LIMIT * 0.9

PROBLEM = Problem(statement="test", reference="x")
CLAIM = Claim(answer="x")


@dataclass(frozen=True)
class Instant:
    """Answers at once."""

    id = "instant"
    independence = IndependenceClass.NUMERIC

    def check(self, problem: Problem, claim: Claim) -> Verdict:
        return Verdict(Outcome.PASS, self.id, self.independence, "stub")


@dataclass(frozen=True)
class Stuck:
    """Spins in Python, as a hung simplification does, until released."""

    release: threading.Event
    id = "stuck"
    independence = IndependenceClass.SYMBOLIC

    def check(self, problem: Problem, claim: Claim) -> Verdict:
        deadline = time.monotonic() + GIVE_UP
        while not self.release.is_set() and time.monotonic() < deadline:
            pass
        return Verdict(Outcome.FAIL, self.id, self.independence, "was never interrupted")


@dataclass(frozen=True)
class Broken:
    """Breaks the protocol by raising."""

    id = "broken"
    independence = IndependenceClass.SYMBOLIC

    def check(self, problem: Problem, claim: Claim) -> Verdict:
        raise RuntimeError("checker bug")


@pytest.fixture
def release() -> Iterator[threading.Event]:
    """Lets any check abandoned in a worker thread finish when the test ends."""
    event = threading.Event()
    yield event
    event.set()


def on_main_thread[T](call: Callable[[], T]) -> T:
    return call()


def on_worker_thread[T](call: Callable[[], T]) -> T:
    results: list[T] = []
    errors: list[BaseException] = []

    def target() -> None:
        try:
            results.append(call())
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=target)
    thread.start()
    thread.join()
    if errors:
        raise errors[0]
    return results[0]


def with_an_alarm_already_pending[T](call: Callable[[], T]) -> T:
    signal.setitimer(signal.ITIMER_REAL, 60)
    try:
        return call()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


# Where the check is called from decides how the limit is enforced: by an alarm
# on a free main thread, by a worker thread everywhere else.
CALLERS = [
    pytest.param(on_main_thread, id="main thread"),
    pytest.param(on_worker_thread, id="worker thread"),
    pytest.param(with_an_alarm_already_pending, id="alarm already pending", marks=needs_alarm),
]


def timed[T](call: Callable[[], T]) -> tuple[T, float]:
    start = time.monotonic()
    result = call()
    return result, time.monotonic() - start


@pytest.mark.parametrize("caller", CALLERS)
def test_stuck_check_is_inconclusive_inside_the_limit(
    caller: Callable[[Callable[[], Verdict]], Verdict], release: threading.Event
) -> None:
    checker = WithTimeout(Stuck(release), seconds=LIMIT)
    verdict, elapsed = timed(lambda: caller(lambda: checker.check(PROBLEM, CLAIM)))
    assert verdict.outcome is Outcome.INCONCLUSIVE
    assert verdict.reason == "timed out at the 0.2 second limit"
    assert verdict.evidence == {"timeout_seconds": "0.2"}
    assert verdict.checker == "stuck"
    assert verdict.independence is IndependenceClass.SYMBOLIC
    assert EARLIEST <= elapsed < LIMIT + SLACK


@pytest.mark.parametrize("caller", CALLERS)
def test_check_that_finishes_in_time_is_returned_unchanged(
    caller: Callable[[Callable[[], Verdict]], Verdict],
) -> None:
    inner = Instant()
    expected = inner.check(PROBLEM, CLAIM)
    verdict = caller(lambda: WithTimeout(inner, seconds=LIMIT).check(PROBLEM, CLAIM))
    assert verdict == expected


@pytest.mark.parametrize("caller", CALLERS)
def test_error_from_a_broken_checker_is_not_hidden(
    caller: Callable[[Callable[[], Verdict]], Verdict],
) -> None:
    with pytest.raises(RuntimeError, match="checker bug"):
        caller(lambda: WithTimeout(Broken(), seconds=LIMIT).check(PROBLEM, CLAIM))


# (reference, claimed answer). Each keeps the simplifier busy for far longer
# than the limit, and each is within what the parser accepts.
SLOW_EXPRESSIONS = {
    "large powers to expand": ("(x + 1)^1000 * (x + 2)^1000", "(x^2 + 3*x + 2)^1000 + 1"),
    "large trigonometric powers": ("sin(x)^1000 + cos(x)^1000", "(sin(x)^2 + cos(x)^2)^500"),
    "nested radicals to a large power": ("sqrt(x + sqrt(x + sqrt(x + sqrt(x + 1))))^999", "x"),
}


# Without an alarm the abandoned simplification would keep running in a worker
# thread for the rest of the test session, so these need the alarm.
@needs_alarm
@pytest.mark.parametrize("case", SLOW_EXPRESSIONS, ids=list(SLOW_EXPRESSIONS))
def test_slow_expression_is_inconclusive_inside_the_limit(case: str) -> None:
    reference, answer = SLOW_EXPRESSIONS[case]
    checker = WithTimeout(SymbolicEquivalence(), seconds=LIMIT)
    problem = Problem(statement="test", reference=reference)
    verdict, elapsed = timed(lambda: checker.check(problem, Claim(answer=answer)))
    assert verdict.outcome is Outcome.INCONCLUSIVE
    assert verdict.reason == "timed out at the 0.2 second limit"
    assert verdict.checker == "symbolic-equivalence"
    assert verdict.independence is IndependenceClass.SYMBOLIC
    assert EARLIEST <= elapsed < LIMIT + SLACK


@needs_alarm
def test_checker_still_works_after_a_timeout() -> None:
    checker = WithTimeout(SymbolicEquivalence(), seconds=LIMIT)
    reference, answer = SLOW_EXPRESSIONS["large powers to expand"]
    slow = Problem(statement="test", reference=reference)
    assert checker.check(slow, Claim(answer=answer)).outcome is Outcome.INCONCLUSIVE

    patient = WithTimeout(SymbolicEquivalence())
    quick = Problem(statement="Expand", reference="x^2 + 2*x + 1")
    assert patient.check(quick, Claim(answer="(x + 1)^2")).outcome is Outcome.PASS
    assert patient.check(quick, Claim(answer="x^2 + x + 1")).outcome is Outcome.FAIL


@needs_alarm
@pytest.mark.parametrize("inner", ["instant", "stuck"])
def test_alarm_is_put_back_as_it_was(inner: str, release: threading.Event) -> None:
    def handler(signum: int, frame: FrameType | None) -> None:
        raise AssertionError("the test's own alarm handler should never run")

    checker: Checker = Instant() if inner == "instant" else Stuck(release)
    before = signal.signal(signal.SIGALRM, handler)
    try:
        WithTimeout(checker, seconds=LIMIT).check(PROBLEM, CLAIM)
        assert signal.getsignal(signal.SIGALRM) is handler
        assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    finally:
        signal.signal(signal.SIGALRM, before)


@needs_alarm
def test_pending_alarm_is_left_alone(release: threading.Event) -> None:
    def handler(signum: int, frame: FrameType | None) -> None:
        raise AssertionError("the test's own alarm handler should never run")

    before = signal.signal(signal.SIGALRM, handler)
    signal.setitimer(signal.ITIMER_REAL, 60)
    try:
        verdict = WithTimeout(Stuck(release), seconds=LIMIT).check(PROBLEM, CLAIM)
        assert verdict.outcome is Outcome.INCONCLUSIVE
        assert signal.getsignal(signal.SIGALRM) is handler
        assert signal.getitimer(signal.ITIMER_REAL)[0] > 50
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def test_shorter_outer_limit_wins_when_wrappers_are_nested(release: threading.Event) -> None:
    checker = WithTimeout(WithTimeout(Stuck(release), seconds=GIVE_UP), seconds=LIMIT)
    verdict, elapsed = timed(lambda: checker.check(PROBLEM, CLAIM))
    assert verdict.outcome is Outcome.INCONCLUSIVE
    assert verdict.reason == "timed out at the 0.2 second limit"
    assert elapsed < LIMIT + SLACK


def test_wrapper_is_a_checker_with_the_wrapped_identity() -> None:
    inner = SymbolicEquivalence()
    wrapped = WithTimeout(inner)
    assert isinstance(wrapped, Checker)
    assert wrapped.id == inner.id
    assert wrapped.independence is inner.independence
    assert wrapped.seconds == DEFAULT_TIMEOUT_SECONDS


def test_whole_seconds_are_reported_without_a_decimal_point(release: threading.Event) -> None:
    verdict = on_worker_thread(lambda: WithTimeout(Stuck(release), seconds=1).check(PROBLEM, CLAIM))
    assert verdict.reason == "timed out at the 1 second limit"


BAD_LIMITS = {
    "zero": 0.0,
    "negative": -1.0,
    "not a number": float("nan"),
    "infinite": float("inf"),
}


@pytest.mark.parametrize("case", BAD_LIMITS, ids=list(BAD_LIMITS))
def test_limit_must_be_positive_and_finite(case: str) -> None:
    with pytest.raises(ValueError, match="timeout must be a positive number of seconds"):
        WithTimeout(Instant(), seconds=BAD_LIMITS[case])
