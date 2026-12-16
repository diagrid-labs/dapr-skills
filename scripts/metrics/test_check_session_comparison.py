#!/usr/bin/env python3
"""Tests for the session-comparison gate.

Run: python3 scripts/metrics/test_check_session_comparison.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_session_comparison import metrics_rows, verdict  # noqa: E402
from session_metrics import DIVIDER, HEADER, row  # noqa: E402


def metrics(client: str, **over) -> dict:
    m = dict(client=client, model="opus", plugin="0.9.1", tokens_in=1000, tokens_out=200, model_requests=10,
             tool_calls=8, diagrid_calls=6, failed_calls=0, repeated_calls=0, user_turns=2,
             skills={"diagrid-setup": 900}, skill_bytes=900, wall_seconds=190)
    return {**m, **over}


# Rows from session_metrics.row itself, so the gate cannot drift from what the script prints.
# "claude-code" is the label read_claude gives a Claude Code session.
MAIN = row(metrics("claude-code 2.1.3"))
BRANCH = row(metrics("claude-code 2.1.3", plugin="0.9.2", tokens_in=900, wall_seconds=170))
CODEX = row(metrics("codex", model=None, plugin=None, tokens_in=None, tokens_out=None, model_requests=None,
                    skills={}, skill_bytes=0, wall_seconds=None))
TWO = f"## Before and after\n\nmain\n{HEADER}\n{DIVIDER}\n{MAIN}\n\nbranch\n{BRANCH}\n"


def main() -> int:
    skill, command, other = ["skills/a/SKILL.md"], ["commands/try-agent.md"], ["README.md", "scripts/x.py"]
    cases = [
        ("skill change, no comparison", verdict(skill, "Fixes a thing."), False),
        ("a commands/ path is not gated in this repo", verdict(command, ""), True),
        ("skill change, one row", verdict(skill, f"{HEADER}\n{DIVIDER}\n{MAIN}\n"), False),
        ("skill change, header only", verdict(skill, f"{HEADER}\n{DIVIDER}\n"), False),
        ("skill change, two rows", verdict(skill, TWO), True),
        ("rows from two clients", verdict(skill, f"{MAIN}\n{CODEX}\n"), True),
        ("one valid row and one with a wrong cell count", verdict(skill, f"{MAIN}\n| claude | opus |\n"), False),
        ("one valid row and one from an unknown client",
         verdict(skill, f"{MAIN}\n{BRANCH.replace('claude-code', 'bard', 1)}\n"), False),
        ("one valid row and one with an empty client cell",
         verdict(skill, f"{MAIN}\n{BRANCH.replace('claude-code 2.1.3', '', 1)}\n"), False),
        ("a client without a recorded version still counts",
         verdict(skill, f"{MAIN}\n{BRANCH.replace('claude-code 2.1.3', 'claude-code', 1)}\n"), True),
        ("a row labelled with the --client name counts",
         verdict(skill, f"{MAIN}\n{BRANCH.replace('claude-code 2.1.3', 'claude 2.1.3', 1)}\n"), True),
        ("no gated file, no comparison", verdict(other, ""), True),
        ("no files at all", verdict([], ""), True),
        ("indented rows still count", verdict(skill, f"  {MAIN}\n  {BRANCH}\n"), True),
        ("the same row pasted twice counts once", verdict(skill, f"{BRANCH}\n{BRANCH}\n"), False),
        ("the same row with different cell spacing counts once",
         verdict(skill, f"{BRANCH}\n{BRANCH.replace(' | ', '|')}\n"), False),
        ("a body with CRLF line endings still yields two rows", verdict(skill, TWO.replace("\n", "\r\n")), True),
        ("header and divider are not rows", None if len(metrics_rows(TWO)) == 2 else "x", True),
    ]

    failures = 0
    for name, problem, should_pass in cases:
        ok = (problem is None) == should_pass
        failures += not ok
        print(f"  {'ok  ' if ok else 'FAIL'}  {name}")
    print()
    if failures:
        print(f"{failures} of {len(cases)} session-comparison tests failed", file=sys.stderr)
        return 1
    print(f"all {len(cases)} session-comparison tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
