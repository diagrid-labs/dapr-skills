#!/usr/bin/env python3
"""Tests for the session-comparison gate.

Run: python3 scripts/metrics/test_check_session_comparison.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_session_comparison import (  # noqa: E402
    REPO, SCENARIO_DIR, ScenarioError, load_scenarios, metrics_rows, required_scenarios, rows_by_scenario, verdict,
)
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

# Four rows that differ from each other, for the scenario cases.
A1, A2, B1, B2 = (row(metrics("claude-code 2.1.3", tokens_in=n)) for n in (1, 2, 3, 4))
SCENARIOS = {
    "alpha": {"id": "alpha", "skill": "alpha", "eval": 1, "prompt_source": "x",
              "covers": ["skills/alpha/**", "skills/dapr-shared/shared-*"]},
    "beta": {"id": "beta", "skill": "beta", "eval": 1, "prompt_source": "x",
             "covers": ["skills/beta/**", "skills/dapr-shared/shared-*"]},
}


def under(*sections: tuple[str, tuple[str, ...]]) -> str:
    """A PR body with one '### Scenario: <id>' heading per section, then its rows."""
    return "## Before and after\n\n" + "".join(
        f"### Scenario: {sid}\n\n{HEADER}\n{DIVIDER}\n" + "".join(f"{r}\n" for r in rows) + "\n"
        for sid, rows in sections
    )


def routed(paths: list[str], body: str) -> str | None:
    return verdict(paths, body, SCENARIOS)


def load_error(files: dict[str, str] | None, *needles: str) -> str | None:
    """None (a pass) when load_scenarios raises ScenarioError naming every needle.
    files is the scenario folder's contents, or None for no folder at all."""
    with tempfile.TemporaryDirectory() as root:
        if files is not None:
            folder = Path(root) / SCENARIO_DIR
            folder.mkdir(parents=True)
            for name, text in files.items():
                (folder / name).write_text(text, encoding="utf-8")
        try:
            load_scenarios(Path(root))
        except ScenarioError as exc:
            return contains(str(exc), *needles)
    return "no ScenarioError"


def holds(condition: bool) -> str | None:
    return None if condition else "does not hold"


def contains(problem: str | None, *needles: str) -> str | None:
    """None (a pass) when the failure message holds every needle, else a note that something is missing.
    A verdict of None, which is no failure at all, counts as missing."""
    if problem is None:
        return "no failure message"
    missing = [n for n in needles if n not in problem]
    return f"missing {missing}" if missing else None


def main() -> int:
    skill, command, other = ["skills/a/SKILL.md"], ["commands/try-agent.md"], ["README.md", "scripts/x.py"]
    alpha, beta, shared = ["skills/alpha/SKILL.md"], ["skills/beta/refs/x.md"], ["skills/dapr-shared/shared-x.md"]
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
        # Scenario routing. alpha and beta both cover skills/dapr-shared/shared-*.
        ("a scenario's own skill wants that scenario's rows, so rows under another heading fail",
         routed(alpha, under(("beta", (B1, B2)))), False),
        ("rows under the right heading pass", routed(alpha, under(("alpha", (A1, A2)))), True),
        ("rows under the right heading pass with the other scenario also measured",
         routed(alpha, under(("alpha", (A1, A2)), ("beta", (B1, B2)))), True),
        ("an unknown scenario id fails even when the right rows are there",
         routed(alpha, under(("alpha", (A1, A2)), ("alhpa", (B1, B2)))), False),
        ("an unknown scenario id names the known ids",
         contains(routed(alpha, under(("nope", (A1, A2)))), "nope", "alpha", "beta"), True),
        ("one row under two headings satisfies neither",
         routed(alpha, under(("alpha", (A1, A2)), ("beta", (A1, B1)))), False),
        ("one row under two headings satisfies neither, the other way round",
         routed(beta, under(("alpha", (A1, A2)), ("beta", (A1, B1)))), False),
        ("a row under two headings leaves the scenarios with their other rows intact",
         routed(alpha, under(("alpha", (A1, A2, B2)), ("beta", (A1, B1)))), True),
        ("two identical rows under one heading are not a before and after",
         routed(alpha, under(("alpha", (A1, A1)))), False),
        ("the same scenario heading twice merges its rows",
         routed(alpha, under(("alpha", (A1,)), ("alpha", (A2,)))), True),
        ("a gated path no scenario covers accepts two rows from any one scenario",
         routed(["skills/gamma/SKILL.md"], under(("beta", (B1, B2)))), True),
        ("a gated path no scenario covers still wants two rows",
         routed(["skills/gamma/SKILL.md"], under(("beta", (B1,)), ("alpha", (A1,)))), False),
        ("a deleted skill folder still produces a verdict, a pass",
         routed(["skills/removed/SKILL.md", "skills/removed/refs/x.md"], under(("alpha", (A1, A2)))), True),
        ("a deleted skill folder still produces a verdict, a failure",
         contains(routed(["skills/removed/SKILL.md"], "Fixes a thing."), "alpha", "beta"), True),
        ("a shared template is satisfied by any one scenario that covers it, the first",
         routed(shared, under(("alpha", (A1, A2)))), True),
        ("a shared template is satisfied by any one scenario that covers it, the second",
         routed(shared, under(("beta", (B1, B2)))), True),
        ("a shared template with rows under no heading fails", routed(shared, f"{A1}\n{A2}\n"), False),
        ("two changed skills each want their own scenario",
         routed(alpha + beta, under(("alpha", (A1, A2)))), False),
        ("two changed skills pass with a pair each",
         routed(alpha + beta, under(("alpha", (A1, A2)), ("beta", (B1, B2)))), True),
        ("a shared template rides on the scenario another changed path already needs",
         routed(alpha + shared, under(("alpha", (A1, A2)))), True),
        ("rows before any scenario heading belong to no scenario", routed(alpha, TWO), False),
        ("rows under a later heading that is not a scenario do not count",
         routed(alpha, under(("alpha", (A1,))) + f"### Notes\n\n{A2}\n"), False),
        ("an ungated change needs no rows when scenarios are given", routed(other, ""), True),
        ("an empty scenario set does not relax the gate, rows anywhere do not pass", verdict(skill, TWO, {}), False),
        ("an empty scenario set still lets an ungated change through", verdict(other, "", {}), True),
        ("scenarios=None means no routing, rows anywhere count", verdict(skill, TWO, None), True),
        ("rows under #### main and #### branch stay in their scenario",
         routed(alpha, f"### Scenario: alpha\n\n#### main\n{A1}\n\n#### branch\n{A2}\n"), True),
        ("a heading of the same level ends the scenario",
         routed(alpha, f"### Scenario: alpha\n{A1}\n### Test plan\n{A2}\n"), False),
        ("a higher-level heading ends the scenario",
         routed(alpha, f"### Scenario: alpha\n{A1}\n## Test plan\n{A2}\n"), False),
        ("a # comment inside a code fence does not end the scenario",
         routed(alpha, f"### Scenario: alpha\n```\n# main\n{A1}\n# branch\n{A2}\n```\n"), True),
        ("an unknown id is echoed as typed, not lowercased",
         contains(routed(alpha, under(("Nope", (A1, A2)))), "'Nope'"), True),
        ("an empty scenario id is named as empty",
         contains(routed(alpha, f"### Scenario:\n{A1}\n{A2}\n"), "(empty id)"), True),
        ("several unknown ids read as a plural",
         contains(routed(alpha, under(("x", (A1,)), ("y", (A2,)))), "'x', 'y', which are not a scenario"), True),
        ("a missing scenario directory is an error, not no routing", load_error(None), True),
        ("an empty scenario directory is an error", load_error({}), True),
        ("malformed JSON is an error naming the file", load_error({"bad.json": "{"}, "bad.json"), True),
        ("a missing id is an error naming the file", load_error({"a.json": '{"covers": []}'}, "a.json"), True),
        ("a missing covers is an error naming the file", load_error({"a.json": '{"id": "a"}'}, "a.json"), True),
        ("a duplicate id is an error naming the second file",
         load_error({"a.json": '{"id": "a", "covers": []}', "b.json": '{"id": "a", "covers": []}'}, "b.json"), True),
        ("a heading is CRLF-safe", routed(alpha, under(("alpha", (A1, A2))).replace("\n", "\r\n")), True),
        ("a CRLF heading leaves no carriage return on the id",
         holds(list(rows_by_scenario(under(("alpha", (A1, A2))).replace("\n", "\r\n"))) == ["alpha"]), True),
        ("a heading id is lowercased and stripped",
         routed(alpha, under(("  Alpha  ", (A1, A2)))), True),
        ("rows_by_scenario drops a row found under two headings and collapses a repeat",
         holds(rows_by_scenario(under(("alpha", (A1, A1, A2)), ("beta", (A1, B1)))) == {"alpha": metrics_rows(A2), "beta": metrics_rows(B1)}), True),
        ("required_scenarios gives one acceptable set per gated path, an uncovered path any scenario",
         holds(required_scenarios(alpha + shared + ["skills/gamma/SKILL.md", "README.md"], SCENARIOS)
         == {alpha[0]: {"alpha"}, shared[0]: {"alpha", "beta"}, "skills/gamma/SKILL.md": {"alpha", "beta"}}), True),
        ("the failure message names the wanted scenario, the ids, the command and the heading",
         contains(routed(alpha, under(("beta", (B1, B2)))), "alpha", "beta", "session_metrics.py --latest",
                  "### Scenario: <scenario-id>", "skills/alpha/SKILL.md"), True),
        ("a shared template's message offers every scenario that would do",
         contains(routed(shared, ""), "alpha", "beta", "one of"), True),
        ("no message mentions commands/",
         holds("commands/" not in (routed(alpha + shared, "") or "") + (routed(alpha, under(("zzz", ()))) or "")), True),
        ("each real scenario's id equals its file's stem",
         holds(all(sid == f.stem for sid, f in zip(load_scenarios(REPO), sorted((REPO / SCENARIO_DIR).glob("*.json"))))
               and len(load_scenarios(REPO)) == len(list((REPO / SCENARIO_DIR).glob("*.json")))), True),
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
