"""The decision itself. No input or output here, so it is easy to test and reuse."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    confidence: float
    correct: bool


@dataclass(frozen=True)
class Result:
    verdict: str              # "run", "wait" or "keep"
    threshold: float | None   # act alone at or above this confidence
    cases: int                # cases in the untouched test half
    automated: int            # test cases the AI would have handled alone
    errors: int               # wrong ones among those
    error_high: float         # upper 95% bound on the error rate
    break_even: float         # error rate at which AI and human cost the same
    saving: float             # observed saving per case, over all test cases
    saving_low: float         # the same saving if the error rate is at its bound
    cases_needed: int | None  # automated test cases needed at this error rate


def _cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for a binomial, summed in logs so that large n is safe."""
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    a, b, top = math.log(p), math.log1p(-p), math.lgamma(n + 1)
    return min(1.0, math.fsum(
        math.exp(top - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * a + (n - i) * b)
        for i in range(k + 1)))


def upper_error(errors: int, n: int, level: float = 0.95) -> float:
    """One-sided exact (Clopper-Pearson) upper bound on an error rate.

    Zero errors in 20 cases does not mean a zero error rate: this gives 13.9%.
    """
    if n == 0 or errors >= n:
        return 1.0
    lo, hi = errors / n, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if _cdf(errors, n, mid) > 1 - level:
            lo = mid
        else:
            hi = mid
    return hi


def _best_threshold(cases: list[Case], human: float, wrong: float) -> float | None:
    """Cheapest rule on these cases. None means a human handles everything."""
    best, best_gain, gain = None, 0.0, 0.0
    ordered = sorted(cases, key=lambda c: -c.confidence)
    for i, case in enumerate(ordered):
        gain += human - (0 if case.correct else wrong)
        last_of_ties = i + 1 == len(ordered) or ordered[i + 1].confidence != case.confidence
        if last_of_ties and gain > best_gain:
            best, best_gain = case.confidence, gain
    return best


def _needed(rate: float, limit: float) -> int | None:
    """Automated cases needed before the bound drops under the limit."""
    if rate >= limit:
        return None
    def ok(n: int) -> bool:
        return upper_error(round(rate * n), n) < limit
    n = 1
    while not ok(n):
        n *= 2
        if n > 200_000:
            return None
    low = n // 2
    while n - low > 1:
        mid = (n + low) // 2
        if ok(mid):
            n = mid
        else:
            low = mid
    return n


def judge(first: list[Case], test: list[Case], review_cost: float, error_cost: float,
          human_error: float = 0.0) -> Result:
    """Pick a threshold on the first cases and judge it on the test cases."""
    if not (0 < review_cost < math.inf and 0 < error_cost < math.inf):
        raise ValueError("costs must be above zero")
    if not 0 <= human_error < 1:
        raise ValueError("human error rate must be from 0 up to 1")
    if not first or not test:
        raise ValueError("at least two cases are needed")
    human = review_cost + human_error * error_cost
    limit = human / error_cost
    threshold = _best_threshold(first, human, error_cost)
    acted = [] if threshold is None else [c for c in test if c.confidence >= threshold]
    n, errors = len(acted), sum(not c.correct for c in acted)
    high = upper_error(errors, n)
    share = n / len(test)
    rate = errors / n if n else 0.0
    saving = share * (human - rate * error_cost)
    low = share * (human - high * error_cost)
    if not n or saving <= 0:
        verdict, needed = "keep", None
    elif low > 0:
        verdict, needed = "run", None
    else:
        verdict, needed = "wait", _needed(rate, limit)
    return Result(verdict, threshold, len(test), n, errors, high, limit, saving, low, needed)


def decide(cases: list[Case], review_cost: float, error_cost: float,
           human_error: float = 0.0, seed: int = 0) -> Result:
    """Shuffle, split in two, and judge on the half that had no part in the choice."""
    shuffled = list(cases)
    random.Random(seed).shuffle(shuffled)
    half = len(shuffled) // 2
    return judge(shuffled[:half], shuffled[half:], review_cost, error_cost, human_error)
