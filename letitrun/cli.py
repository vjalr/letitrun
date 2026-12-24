from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict

from .core import Case, Result, decide

YES, NO = {"1", "yes", "true", "y", "correct"}, {"0", "no", "false", "n", "wrong"}


def read(path: str, by: str | None) -> dict[str, list[Case]]:
    groups: dict[str, list[Case]] = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        names = set(rows.fieldnames or [])
        pair = {"ai", "final"} <= names
        if "confidence" not in names or not (pair or "correct" in names):
            raise ValueError("the file needs 'confidence' and either 'correct' or both 'ai' and 'final'")
        if by and by not in names:
            raise ValueError(f"there is no column called '{by}'")
        for line, row in enumerate(rows, 2):
            try:
                confidence = float(row["confidence"])
            except (TypeError, ValueError):
                raise ValueError(f"line {line}: confidence is not a number") from None
            if not 0 <= confidence <= 1:
                raise ValueError(f"line {line}: confidence must be from 0 to 1")
            if "correct" in names:
                word = (row["correct"] or "").strip().lower()
                if word not in YES | NO:
                    raise ValueError(f"line {line}: 'correct' must be yes or no")
                good = word in YES
            else:
                ai, final = (row["ai"] or "").strip().lower(), (row["final"] or "").strip().lower()
                if not ai or not final:
                    raise ValueError(f"line {line}: 'ai' or 'final' is empty")
                good = ai == final
            groups.setdefault((row[by] or "(blank)") if by else "All cases", []).append(Case(confidence, good))
    if not groups:
        raise ValueError("the file has no cases")
    return groups


def explain(name: str, r: Result) -> str:
    out = [name]
    if r.verdict == "keep":
        out.append("  KEEP THE HUMAN. Acting alone did not save money on the test cases.")
        if not r.automated:
            return "\n".join(out)
    elif r.verdict == "run":
        out.append(f"  LET IT RUN when confidence is {r.threshold:g} or higher. Send the rest to a human.")
    else:
        out.append(f"  NOT YET. It looks good at confidence {r.threshold:g} or higher, but the evidence is too thin.")
        if r.cases_needed:
            out.append(f"  At this error rate, about {r.cases_needed} automated test cases would settle it.")
    out += [f"  Test cases: {r.cases}, handled alone: {r.automated}, wrong: {r.errors}",
            f"  Error rate: {r.errors / r.automated:.1%} seen, could be as high as {r.error_high:.1%}. Break-even is {r.break_even:.1%}.",
            f"  Saving per case: {r.saving:.2f} seen, {r.saving_low:.2f} in the cautious case"]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="letitrun", description="Is this AI good enough to act without a human check?")
    p.add_argument("file", help="CSV of past cases")
    p.add_argument("--review-cost", type=float, required=True, help="cost of a human handling one case")
    p.add_argument("--error-cost", type=float, required=True, help="cost of one wrong decision")
    p.add_argument("--human-error", type=float, default=0.0, help="how often the human is wrong, 0 to 1 (default 0)")
    p.add_argument("--by", help="column to judge separately, such as category")
    p.add_argument("--seed", type=int, default=0, help="changes how cases are split in two")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        results = {}
        for name, cases in read(a.file, a.by).items():
            if len(cases) < 2:
                print(f"{name}: skipped, only one case", file=sys.stderr)
                continue
            results[name] = decide(cases, a.review_cost, a.error_cost, a.human_error, a.seed)
    except (OSError, ValueError) as e:
        print(f"letitrun: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({k: asdict(v) for k, v in results.items()}, indent=2))
    else:
        print("\n\n".join(explain(k, v) for k, v in results.items()))
    return 0
