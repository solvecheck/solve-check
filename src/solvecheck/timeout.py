"""A time limit for any check.

Symbolic work can run for a very long time on awkward or adversarial input.
``WithTimeout`` wraps a checker so that a check which overruns its limit comes
back as ``INCONCLUSIVE`` with a timeout reason. It never guesses an outcome for
work it did not see finish.

The limit is enforced in one of two ways:

* **Alarm.** On the main thread of a POSIX process the wrapper sets a one-shot
  interval timer. When it fires, the check is interrupted where it stands and
  the work stops.
* **Worker thread.** Everywhere else (a non-main thread, Windows, or a process
  that already has an alarm pending) the check runs in a daemon thread and the
  wrapper stops waiting when the limit passes. Python cannot stop a thread, so
  the abandoned check keeps running in the background until it finishes or the
  process exits.

Known limits: both paths rely on the interpreter switching between bytecodes,
so a single long call into C code can overrun the limit. Running checks in a
separate process would remove that limit and the leftover thread, and is a
separate backlog item.
"""

from __future__ import annotations

import math
import signal
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from types import FrameType

from solvecheck.types import Checker, Claim, IndependenceClass, Outcome, Problem, Verdict

DEFAULT_TIMEOUT_SECONDS = 5.0


@dataclass(frozen=True, slots=True)
class WithTimeout:
    """Run ``checker`` under a time limit of ``seconds``.

    The wrapper is itself a checker. It reports the wrapped checker's id and
    independence class, so a verdict reads the same with or without it.
    """

    checker: Checker
    seconds: float = DEFAULT_TIMEOUT_SECONDS

    def __post_init__(self) -> None:
        if not (math.isfinite(self.seconds) and self.seconds > 0):
            raise ValueError(f"timeout must be a positive number of seconds, got {self.seconds!r}")

    @property
    def id(self) -> str:
        return self.checker.id

    @property
    def independence(self) -> IndependenceClass:
        return self.checker.independence

    def check(self, problem: Problem, claim: Claim) -> Verdict:
        verdict = _run(lambda: self.checker.check(problem, claim), self.seconds)
        if verdict is None:
            limit = f"{self.seconds:g}"
            return Verdict(
                outcome=Outcome.INCONCLUSIVE,
                checker=self.id,
                independence=self.independence,
                reason=f"timed out at the {limit} second limit",
                evidence={"timeout_seconds": limit},
            )
        return verdict


class _Expired(BaseException):
    """Raised by the alarm handler when the limit passes.

    Deliberately not an ``Exception``: checkers catch ``Exception`` broadly so
    they never raise, and that must not swallow the timeout.
    """


def _run(work: Callable[[], Verdict], seconds: float) -> Verdict | None:
    """Return the verdict from ``work``, or ``None`` if it overran ``seconds``."""
    if (
        sys.platform == "win32"
        or threading.current_thread() is not threading.main_thread()
        # Someone else has an alarm pending. Leave it alone.
        or signal.getitimer(signal.ITIMER_REAL)[0] > 0
        # A handler installed from C cannot be put back from Python.
        or signal.getsignal(signal.SIGALRM) is None
    ):
        return _run_in_thread(work, seconds)

    def on_alarm(signum: int, frame: FrameType | None) -> None:
        raise _Expired

    previous = signal.signal(signal.SIGALRM, on_alarm)
    try:
        try:
            # One shot, no repeat: at most one _Expired is ever raised, so the
            # handlers below cannot themselves be interrupted by a second one.
            signal.setitimer(signal.ITIMER_REAL, seconds)
            return work()
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    except _Expired:
        return None
    finally:
        signal.signal(signal.SIGALRM, previous)


def _run_in_thread(work: Callable[[], Verdict], seconds: float) -> Verdict | None:
    verdicts: list[Verdict] = []
    errors: list[BaseException] = []

    def target() -> None:
        try:
            verdicts.append(work())
        except BaseException as exc:  # re-raised in the calling thread
            errors.append(exc)

    worker = threading.Thread(target=target, name="solvecheck-timeout", daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        return None
    if errors:
        raise errors[0]
    return verdicts[0]
