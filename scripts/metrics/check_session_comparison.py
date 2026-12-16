#!/usr/bin/env python3
"""Fail a pull request that changes skills without a before-and-after session comparison.

A skill change can quietly make the connect flow slow again: an extra question,
a serial call, a longer skill. The evals grade correctness only, so the PR
description must carry two rows from scripts/metrics/session_metrics.py for the
connect-an-agent case, one measured on main and one on the branch. This gate
only checks that the rows are there. A reviewer judges the numbers.

Run: PR_BODY="..." python3 scripts/metrics/check_session_comparison.py [base-ref]
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_metrics import CLIENTS, COLUMNS  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
GATED_PREFIXES = ("skills/",)
ROWS_NEEDED = 2

# The first word of a row's client cell. session_metrics.py labels Claude Code
# rows "claude-code", while CLIENTS is keyed by the --client value "claude", so
# take both.
ROW_CLIENTS = set(CLIENTS) | {"claude-code"}


def metrics_rows(body: str) -> list[str]:
    """Table rows in the shape session_metrics.py prints: one cell per column, a known client first."""
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        # The client cell carries its version, e.g. "claude-code 2.1.3".
        client = cells[0].split(maxsplit=1)[0] if cells[0] else ""
        if len(cells) == len(COLUMNS) and client in ROW_CLIENTS:
            # Normalized, so the same row re-pasted with different cell spacing dedupes.
            rows.append(" | ".join(cells))
    return rows


def touches_gated(paths: list[str]) -> list[str]:
    return sorted(p for p in paths if p.startswith(GATED_PREFIXES))


def verdict(paths: list[str], body: str) -> str | None:
    """None when the PR passes, else why it fails."""
    touched = touches_gated(paths)
    if not touched:
        return None
    # Identical rows count once: the same row pasted twice is not a before and after.
    found = len(set(metrics_rows(body)))
    if found >= ROWS_NEEDED:
        return None
    return (
        f"{len(touched)} skill file(s) changed, but the PR description has "
        f"{found} distinct session_metrics row(s); {ROWS_NEEDED} are required.\n\n"
        "Run the connect-an-agent case once on main and once on this branch, then paste\n"
        "both rows (the output of `python3 scripts/metrics/session_metrics.py --latest`) under\n"
        "a 'Before and after' heading, labelled main and branch.\n\n"
        "Editing the description re-runs this check; re-running the job does not see the new text."
    )


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else "origin/main"
    body = os.environ.get("PR_BODY", "")
    try:
        merge_base = git("merge-base", base, "HEAD").strip()
        # --no-renames, so moving a file out of skills/ still lists its old path.
        changed = git("diff", "--name-only", "--no-renames", merge_base, "HEAD").splitlines()
    except subprocess.CalledProcessError as exc:
        print(f"cannot diff against {base}: {exc.stderr}", file=sys.stderr)
        return 1

    problem = verdict(changed, body)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    print("no session comparison required, or both rows present")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
