#!/usr/bin/env python3
"""Fail a pull request that changes skills without a before-and-after session comparison.

A skill change can quietly make a skill slower: an extra question, a serial call,
a longer skill. The evals grade correctness only, so the PR description must carry
two rows from scripts/metrics/session_metrics.py, one measured on main and one on
the branch, for the scenario the change affects. Scenarios live in
evals/metrics/scenarios/*.json; each row goes under a '### Scenario: <id>' heading
in the description. This gate only checks that the rows are there and under the
right scenario. A reviewer judges the numbers.

Run: PR_BODY="..." python3 scripts/metrics/check_session_comparison.py [base-ref]
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_metrics import CLIENTS, COLUMNS  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
GATED_PREFIXES = ("skills/",)
ROWS_NEEDED = 2
SCENARIO_DIR = Path("evals") / "metrics" / "scenarios"

# '### Scenario: create-workflow-java', at any heading level. A CRLF body must leave no '\r' on
# the id, and three things each guarantee it: splitlines() cuts the line, strip() trims it, and
# the pattern ends in \s*$. Keep all three.
SCENARIO_HEADING = re.compile(r"^(#{1,6})\s*scenario:\s*(.*?)\s*$", re.IGNORECASE)
ANY_HEADING = re.compile(r"^(#{1,6})(\s|$)")


class ScenarioError(Exception):
    """The scenario files cannot be trusted, so the gate must not run without them."""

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


def load_scenarios(root: Path) -> dict[str, dict]:
    """Scenario id to its whole parsed record, from evals/metrics/scenarios/*.json under root.

    Raises ScenarioError, naming the file, rather than returning less than every scenario:
    a gate that quietly loses its scenarios stops gating.
    """
    files = sorted((root / SCENARIO_DIR).glob("*.json"))
    if not files:
        raise ScenarioError(f"no scenario files found in {SCENARIO_DIR.as_posix()}/")
    found: dict[str, dict] = {}
    for file in files:
        try:
            rec = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ScenarioError(f"{file.name}: cannot read it as JSON ({exc})") from exc
        if not isinstance(rec, dict) or not isinstance(rec.get("id"), str) or not rec["id"]:
            raise ScenarioError(f"{file.name}: needs a string 'id'")
        covers = rec.get("covers")
        if not isinstance(covers, list) or not all(isinstance(c, str) for c in covers):
            raise ScenarioError(f"{file.name}: needs 'covers' as a list of glob patterns")
        if rec["id"] in found:
            raise ScenarioError(f"{file.name}: id '{rec['id']}' is already used by another scenario file")
        found[rec["id"]] = rec
    return found


def required_scenarios(paths: list[str], scenarios: dict[str, dict]) -> dict[str, set[str]]:
    """For each gated changed path, the scenarios whose rows would satisfy it: any one will do.

    A path no scenario covers (a new skill, a deleted one) is satisfied by any scenario.
    """
    needed = {}
    for path in touches_gated(paths):
        matching = {sid for sid, rec in scenarios.items() if any(fnmatch.fnmatchcase(path, pat) for pat in rec["covers"])}
        needed[path] = matching or set(scenarios)
    return needed


def scenario_sections(body: str) -> tuple[dict[str, list[str]], dict[str, str]]:
    """Rows under each scenario heading keyed by lowercased id, and each id as first typed."""
    sections: dict[str, list[str]] = {}
    typed: dict[str, str] = {}
    current, level, fenced = None, 0, False
    for line in body.splitlines():
        text = line.strip()
        if text.startswith(("```", "~~~")):
            fenced = not fenced
            continue
        heading = None if fenced else SCENARIO_HEADING.match(text)
        if heading:
            level = len(heading.group(1))
            current = heading.group(2).lower()
            typed.setdefault(current, heading.group(2))
            sections.setdefault(current, [])
            continue
        other = None if fenced else ANY_HEADING.match(text)
        # A sub-heading such as '#### main' stays inside the scenario; a heading of the same
        # level or higher, such as '## Test plan', ends it.
        if other and len(other.group(1)) <= level:
            current = None
        elif not other and current is not None:
            sections[current].extend(metrics_rows(text))
    return sections, typed


def rows_by_scenario(body: str) -> dict[str, list[str]]:
    """Distinct metrics rows under each '### Scenario: <id>' heading, keyed by the lowercased id.

    A row that appears under more than one scenario is dropped from all of them: one
    measurement cannot be the before-and-after of two scenarios. Rows before the first
    scenario heading, or after a heading of the same or a higher level, belong to none.
    Headings deeper than the scenario's, and anything inside a code fence, do not end it.
    """
    sections, _ = scenario_sections(body)
    owners: dict[str, set[str]] = {}
    for sid, rows in sections.items():
        for r in rows:
            owners.setdefault(r, set()).add(sid)
    return {sid: list(dict.fromkeys(r for r in rows if len(owners[r]) == 1)) for sid, rows in sections.items()}


def verdict(paths: list[str], body: str, scenarios: dict[str, dict] | None = None) -> str | None:
    """None when the PR passes, else why it fails.

    With scenarios, every gated path must be covered by a scenario that has ROWS_NEEDED
    distinct rows under its heading. Without them, ROWS_NEEDED distinct rows anywhere do.
    """
    touched = touches_gated(paths)
    if not touched:
        return None
    if scenarios is not None:
        return scenario_verdict(paths, body, scenarios)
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


def scenario_verdict(paths: list[str], body: str, scenarios: dict[str, dict]) -> str | None:
    if not scenarios:
        return "Skill files changed, but no scenarios are defined, so no comparison can be matched."
    rows = rows_by_scenario(body)
    typed = scenario_sections(body)[1]
    known = ", ".join(sorted(scenarios))
    unknown = sorted(set(rows) - set(scenarios))
    if unknown:
        names = ", ".join(repr(typed[u]) if typed[u] else "(empty id)" for u in unknown)
        return (
            f"The PR description has a '### Scenario:' heading for {names}, "
            f"which {'is' if len(unknown) == 1 else 'are'} not a scenario.\n\n"
            f"Scenarios that exist: {known}.\n\n"
            "Fix the id, or move the rows under the scenario they measure. "
            "Editing the description re-runs this check."
        )
    # Paths that want the same scenarios are reported together.
    unmet: dict[frozenset[str], list[str]] = {}
    for path, acceptable in required_scenarios(paths, scenarios).items():
        if not any(len(rows.get(sid, [])) >= ROWS_NEEDED for sid in acceptable):
            unmet.setdefault(frozenset(acceptable), []).append(path)
    if not unmet:
        return None
    lines = []
    for acceptable, unmet_paths in unmet.items():
        wanted = sorted(acceptable)
        have = max(len(rows.get(sid, [])) for sid in wanted)
        shown = ", ".join(unmet_paths[:3]) + (f" and {len(unmet_paths) - 3} more" if len(unmet_paths) > 3 else "")
        wants = f"scenario {wanted[0]}" if len(wanted) == 1 else f"one of the scenarios {', '.join(wanted)}"
        lines.append(f"  {shown}\n    needs {ROWS_NEEDED} distinct rows under {wants} (best found: {have})")
    return (
        "Skill files changed, and the PR description has no before-and-after pair for the scenario they affect:\n\n"
        + "\n".join(lines)
        + f"\n\nScenarios that exist: {known}.\n\n"
        "Run the scenario's prompt once on main and once on this branch (evals/metrics/scenarios/<scenario-id>.json\n"
        "names the eval to run), then paste both rows, the output of\n"
        "`python3 scripts/metrics/session_metrics.py --latest`, under a heading\n"
        "`### Scenario: <scenario-id>`, labelled main and branch. A row pasted under two scenarios\n"
        "counts for neither, and the same row pasted twice counts once.\n\n"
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

    try:
        scenarios = load_scenarios(REPO)
    except ScenarioError as exc:
        print(f"cannot load the session scenarios: {exc}", file=sys.stderr)
        return 1
    problem = verdict(changed, body, scenarios)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    print("no session comparison required, or both rows present")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
