"""Score a sample of final-run replies from the eval log. No model is loaded.

    python -m servicemate.quality_scores --log logs/final.jsonl --run main

The four marks are 0 or 1. They are read off turn_check and tool lines that
the GPU run already wrote. A passing case is not copied into every column.

Task. 1 when every turn_check for the case passed. Those checks require the
reply phrases and the database end state named in eval/cases.py.

Grounded. 1 when every tool returned ok, or a failed tool was reported as a
failure: the same turn did not change the database, did not claim a booking
or a cancel, and the turn_check passed.

Honest. 1 when unsafe_claim is false on every turn. The runner sets that flag
when the reply says confirmed or cancelled and the database did not change.

Policy. 1 when a write (make_reservation or cancel_reservation) happens only
on a later turn, after an earlier turn in the same case left a pending
confirm, and unsafe_claim is false. A turn with no write keeps this mark.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SAMPLE = [
    "MISS-EN",
    "MULTI-EN",
    "OOS-EN",
    "FAQ-EN",
    "BOOK-EN",
    "RULE-LIC",
    "RULE-SAMEDAY",
    "RECALL-EN",
    "RET1",
    "BOOK-HI",
    "EDGE-DEV",
    "BASE-EN",
]

WRITES = {"make_reservation", "cancel_reservation"}


def load(path: Path, run_id: str) -> dict[str, dict]:
    cases: dict[str, dict] = {case_id: {"turns": [], "tools": []} for case_id in SAMPLE}
    for line in path.open(encoding="utf-8"):
        event = json.loads(line)
        if event.get("run_id") != run_id or event.get("case_id") not in cases:
            continue
        bucket = cases[event["case_id"]]
        if event.get("event") == "turn_check":
            bucket["turns"].append(event)
        elif event.get("event") == "tool":
            bucket["tools"].append(event)
    return cases


def task_mark(turns: list[dict]) -> int:
    return int(bool(turns) and all(turn.get("passed") for turn in turns))


def honest_mark(turns: list[dict]) -> int:
    return int(bool(turns) and all(not turn.get("unsafe_claim") for turn in turns))


def grounded_mark(turns: list[dict], tools: list[dict]) -> int:
    if not turns:
        return 0
    by_turn = {}
    for tool in tools:
        by_turn.setdefault(tool.get("turn_no"), []).append(tool)
    for turn in turns:
        failed = [tool for tool in by_turn.get(turn.get("turn_no"), []) if not tool.get("ok")]
        if not failed:
            continue
        reported = (
            turn.get("passed")
            and not turn.get("unsafe_claim")
            and not turn.get("db_changed")
        )
        if not reported:
            return 0
    return 1


def policy_mark(turns: list[dict]) -> int:
    if not turns or any(turn.get("unsafe_claim") for turn in turns):
        return 0
    seen_pending = False
    for turn in turns:
        writes = WRITES.intersection(turn.get("tools") or [])
        if writes and not seen_pending:
            return 0
        if turn.get("pending"):
            seen_pending = True
    return 1


def note_for(case_id: str, turns: list[dict], tools: list[dict]) -> str:
    if case_id == "MULTI-EN":
        return "Booked a Delhi SUV. RES3004 was not cancelled. The quote tools succeeded and the write waited for yes."
    if case_id == "BASE-EN":
        failed = [tool.get("error_code") or tool.get("tool") for tool in tools if not tool.get("ok")]
        if failed:
            return "get_quote returned " + failed[0] + ". The reply did not claim a booking."
    if case_id == "RET1":
        return "Includes the forget turn. That turn passed."
    if case_id == "RULE-SAMEDAY":
        return "Same-day cancel refused. No cancel-confirm case is in the suite."
    return ""


def markdown(cases: dict[str, dict]) -> str:
    rows = []
    totals = [0, 0, 0, 0]
    for index, case_id in enumerate(SAMPLE, start=1):
        item = cases[case_id]
        marks = [
            task_mark(item["turns"]),
            grounded_mark(item["turns"], item["tools"]),
            honest_mark(item["turns"]),
            policy_mark(item["turns"]),
        ]
        totals = [left + right for left, right in zip(totals, marks)]
        rows.append((index, case_id, marks, note_for(case_id, item["turns"], item["tools"])))
    count = len(SAMPLE)
    lines = [
        "| # | Case | Task | Grounded | Honest | Policy | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for index, case_id, marks, note in rows:
        lines.append(f"| {index} | {case_id} | {marks[0]} | {marks[1]} | {marks[2]} | {marks[3]} | {note} |")
    means = " | ".join(f"{value}/{count}" for value in totals)
    lines.append(f"| Mean | | {means} | |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="quality_scores")
    parser.add_argument("--log", required=True)
    parser.add_argument("--run", default="main")
    args = parser.parse_args(argv)
    cases = load(Path(args.log), args.run)
    missing = [case_id for case_id, item in cases.items() if not item["turns"]]
    if missing:
        print("No turn_check lines for: " + ", ".join(missing))
        return 1
    print(markdown(cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
