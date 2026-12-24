import random

import pytest

from letitrun import Case, decide, upper_error
from letitrun.cli import main


def test_bound_matches_closed_form_for_zero_errors():
    for n in (1, 20, 300):
        assert upper_error(0, n) == pytest.approx(1 - 0.05 ** (1 / n), abs=1e-9)


def test_bound_edges():
    assert upper_error(0, 0) == 1 and upper_error(5, 5) == 1
    assert upper_error(50, 5000) < 0.013


def test_perfect_but_few_cases_is_not_enough():
    r = decide([Case(0.9, True)] * 20, review_cost=1, error_cost=100)
    assert r.verdict == "wait"
    assert upper_error(0, r.cases_needed) < 0.01 <= upper_error(0, r.cases_needed - 1)


def test_many_good_cases_run():
    assert decide([Case(0.9, True)] * 2000, 1, 100).verdict == "run"


def test_bad_ai_keeps_human():
    r = decide([Case(0.9, i % 2 == 0) for i in range(400)], 1, 100)
    assert r.verdict == "keep" and r.threshold is None


def test_threshold_separates_good_from_bad():
    cases = [Case(0.9, True)] * 1000 + [Case(0.4, False)] * 1000
    r = decide(cases, 2, 50)
    assert (r.verdict, r.threshold, r.errors) == ("run", 0.9, 0)


def test_false_go_ahead_is_rare_at_break_even():
    """An AI exactly at break-even should get 'run' at most about 5% of the time."""
    rng, wrong = random.Random(1), 0
    for i in range(400):
        cases = [Case(0.9, rng.random() > 0.05) for _ in range(400)]
        wrong += decide(cases, 5, 100, seed=i).verdict == "run"
    assert wrong / 400 < 0.08


def test_cli_groups_and_errors(tmp_path, capsys):
    f = tmp_path / "a.csv"
    f.write_text("confidence,ai,final,type\n0.9,yes,YES,x\n0.9,no,yes,x\n0.8,a,a,y\n0.8,a,a,y\n")
    assert main([str(f), "--review-cost", "1", "--error-cost", "10", "--by", "type"]) == 0
    assert "x" in capsys.readouterr().out
    f.write_text("confidence,correct\n90,yes\n")
    assert main([str(f), "--review-cost", "1", "--error-cost", "10"]) == 2
    assert "line 2" in capsys.readouterr().err
