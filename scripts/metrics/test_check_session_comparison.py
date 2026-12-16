#!/usr/bin/env python3
"""Tests for the session-comparison gate.

Run: python3 scripts/metrics/test_check_session_comparison.py
"""

from __future__ import annotations

import fnmatch
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_session_comparison import (  # noqa: E402
    BASELINES, REPO, SCENARIO_DIR, ScenarioError, baseline_rows, load_scenarios, make_on_this_branch,
    make_unchanged_since, metrics_rows, recorded_on_main, required_scenarios, rows_by_scenario, uncovered_note, verdict,
)
from session_metrics import COLUMNS, DIVIDER, HEADER, row  # noqa: E402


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


# Baselines. A baselines.md row is a ported row plus four cells; the gate keys it by the ported ten.
BASELINE_COLUMNS = [*COLUMNS, "client version", "model", "commit", "date"]


def recorded(pasted: str, commit: str = "abc1234") -> str:
    """The baselines.md row for a pasted row: the same ten cells, then client version, model, commit, date."""
    return f"{pasted} 2.1.3 | opus | {commit} | 2026-12-16 |"


def baselines_md(*sections: tuple[str, tuple[str, ...]]) -> str:
    head = "| " + " | ".join(BASELINE_COLUMNS) + " |\n|" + "---|" * len(BASELINE_COLUMNS) + "\n"
    return "# Baselines\n\nAppend only.\n\n" + "".join(
        f"## {sid}\n\n{head}" + "".join(f"{r}\n" for r in rows) + "\n" for sid, rows in sections
    )


def parsed(text: str) -> dict:
    with tempfile.TemporaryDirectory() as root:
        file = Path(root) / "baselines.md"
        file.write_bytes(text.encode("utf-8"))
        return baseline_rows(file)


def parse_error(text: str | None, *needles: str) -> str | None:
    """None (a pass) when baseline_rows raises ScenarioError naming every needle. text None is a directory in place of the file."""
    with tempfile.TemporaryDirectory() as root:
        file = Path(root) / "baselines.md"
        if text is None:
            file.mkdir()
        else:
            file.write_bytes(text.encode("utf-8"))
        try:
            baseline_rows(file)
        except ScenarioError as exc:
            return contains(str(exc), *needles)
    return "no ScenarioError"


# A baseline for alpha is recorded at abc1234, one for beta at def5678.
BASE_A = {metrics_rows(A2)[0]: {"scenario": "alpha", "commit": "abc1234"}}
BASE_B = {metrics_rows(B2)[0]: {"scenario": "beta", "commit": "def5678"}}
# The row a PR following the refresh rule appends to baselines.md: alpha's table, a branch commit.
APPENDED = {metrics_rows(A1)[0]: {"scenario": "alpha", "commit": "1111111"}}


def on_main(baselines: dict, *branch: str) -> dict:
    """recorded_on_main with a stub for git: the named commits are the ones this branch appended."""
    return recorded_on_main(baselines, lambda commit: commit in branch)


class Asked:
    """An unchanged_since stub that records what the gate asked and answers from `fresh`."""

    def __init__(self, fresh: bool | set[str]):
        self.fresh, self.calls = fresh, []

    def __call__(self, commit: str, scenario: dict) -> bool:
        self.calls.append((commit, scenario["id"]))
        return self.fresh if isinstance(self.fresh, bool) else commit in self.fresh


def reused(paths: list[str], body: str, baselines: dict | None, unchanged_since) -> str | None:
    return verdict(paths, body, SCENARIOS, baselines, unchanged_since)


class FakeGit:
    """A stand-in for running git: answers by subcommand and records every call. `fail` makes it raise."""

    def __init__(self, ancestor: int = 0, diff: str = "", diff_rc: int = 0, fail: Exception | None = None,
                 changed: list[str] | None = None):
        self.ancestor, self.diff, self.diff_rc, self.fail, self.calls = ancestor, diff, diff_rc, fail, []
        self.changed = changed  # files that differ; the diff then lists those the pathspecs select

    def __call__(self, args: list[str]) -> tuple[int, str]:
        self.calls.append(args)
        if self.fail:
            raise self.fail
        if args[0] == "merge-base":
            return self.ancestor, ""
        if self.changed is not None:
            specs = [a.removeprefix(":(glob)") for a in args[args.index("--") + 1:]]
            return 0, "".join(f"{f}\n" for f in self.changed if any(fnmatch.fnmatchcase(f, sp) for sp in specs))
        return self.diff_rc, self.diff


def answer(git: FakeGit, commit: str = "abc1234", scenario: dict | None = None) -> bool | str:
    return make_unchanged_since("0badc0de", git)(commit, scenario or SCENARIOS["alpha"])


def unchanged(git: FakeGit, commit: str = "abc1234", scenario: dict | None = None) -> bool:
    return answer(git, commit, scenario) is True


def _not_utf8_error() -> bool:
    with tempfile.TemporaryDirectory() as root:
        file = Path(root) / "baselines.md"
        file.write_bytes(b"## alpha\n\xff\xfe\n")
        try:
            baseline_rows(file)
        except ScenarioError as exc:
            return "baselines.md" in str(exc)
    return False


def _star_crossing() -> str | None:
    """None when no tracked skills/ file lets a '*' in a real scenario's covers span a '/'.

    fnmatch (required_scenarios) lets '*' cross '/'; git's :(glob) pathspec (make_unchanged_since) does not.
    If a file only fnmatch selects exists, a PR touching it is gated but a stale baseline is not refused for
    that change, which is the fail-open direction.
    """
    tracked = [f for f in subprocess.run(["git", "ls-files", "skills"], cwd=REPO, capture_output=True, text=True,
                                         check=True).stdout.splitlines() if f]
    for sid, rec in load_scenarios(REPO).items():
        for pat in rec["covers"]:
            only = [f for f in tracked if fnmatch.fnmatchcase(f, pat) and not _glob_matches(f, pat)]
            if only:
                return (f"scenario {sid}: pattern {pat!r} matches {only[0]!r} only because '*' crosses '/'. "
                        "Widen the pattern to '**' to cover the subfolder, or split it into one pattern per folder, "
                        "so git and fnmatch select the same files.")
    return None


def _glob_matches(path: str, pat: str) -> bool:
    """git :(glob) semantics for the patterns covers uses: '*' stays within a segment, '**' spans segments."""
    regex = re.escape(pat).replace(r"\*\*", "\0").replace(r"\*", "[^/]*").replace("\0", ".*").replace(r"\?", "[^/]")
    return re.fullmatch(regex, path) is not None


def _real_baselines_shape() -> bool:
    text = (REPO / BASELINES).read_text(encoding="utf-8")
    ids = list(load_scenarios(REPO))
    headings = [ln[3:].strip() for ln in text.splitlines() if ln.startswith("## ")]
    tables = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("| client |")]
    return headings == ids and tables == ["| " + " | ".join(BASELINE_COLUMNS) + " |"] * len(ids) and "append" in text.lower()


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
        # A gated path no scenario covers requires nothing: the cheapest scenario run twice,
        # pasted for a change it has nothing to do with, is worse than no rows at all.
        ("a gated path no scenario covers requires nothing, so an empty description passes",
         routed(["skills/gamma/SKILL.md"], ""), True),
        ("a gated path no scenario covers requires nothing, so a single stray row passes too",
         routed(["skills/gamma/SKILL.md"], under(("beta", (B1,)), ("alpha", (A1,)))), True),
        ("a covered path beside an uncovered one still needs the covered scenario's rows",
         routed(alpha + ["skills/gamma/SKILL.md"], "Fixes a thing."), False),
        ("a covered path beside an uncovered one passes on the covered scenario's rows alone",
         routed(alpha + ["skills/gamma/SKILL.md"], under(("alpha", (A1, A2)))), True),
        ("a deleted skill folder no scenario covers passes beside another scenario's rows",
         routed(["skills/removed/SKILL.md", "skills/removed/refs/x.md"], under(("alpha", (A1, A2)))), True),
        ("a deleted skill folder no scenario covers passes with no rows at all",
         routed(["skills/removed/SKILL.md"], "Fixes a thing."), True),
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
        ("required_scenarios gives one acceptable set per covered gated path and leaves an uncovered path out",
         holds(required_scenarios(alpha + shared + ["skills/gamma/SKILL.md", "README.md"], SCENARIOS)
         == {alpha[0]: {"alpha"}, shared[0]: {"alpha", "beta"}}), True),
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
        # Recorded baselines as the "before" row. alpha has one pasted row, A1, and a recorded baseline A2.
        ("a recorded baseline is the before when nothing the scenario covers changed",
         reused(alpha, under(("alpha", (A1,))), BASE_A, Asked(True)), True),
        ("a recorded baseline does not count when a covered file changed since its commit",
         reused(alpha, under(("alpha", (A1,))), BASE_A, Asked(False)), False),
        ("a baseline the stub refuses by commit does not count, the other commit's baseline does",
         holds(reused(alpha, under(("alpha", (A1,))), BASE_A, Asked({"0000000"})) is not None
               and reused(alpha, under(("alpha", (A1,))), BASE_A, Asked({"abc1234"})) is None), True),
        ("a baseline recorded for another scenario does not count",
         reused(alpha, under(("alpha", (A1,))), BASE_B, Asked(True)), False),
        ("identical numbers under another scenario's baseline do not count either",
         reused(alpha, under(("alpha", (A1,))), {metrics_rows(A2)[0]: {"scenario": "beta", "commit": "abc1234"}}, Asked(True)), False),
        ("a shared template needs the baseline from the scenario its row is under",
         reused(shared, under(("alpha", (A1,))), BASE_B, Asked(True)), False),
        ("a shared template accepts one row and a baseline from the same scenario",
         reused(shared, under(("beta", (B1,))), BASE_B, Asked(True)), True),
        ("the baseline is asked about with its own commit and the scenario's id",
         holds((s := Asked(True)) is not None and reused(alpha, under(("alpha", (A1,))), BASE_A, s) is None
               and s.calls == [("abc1234", "alpha")]), True),
        ("each scenario's baseline is asked about with its own scenario",
         holds((s := Asked(True)) is not None
               and reused(alpha + beta, under(("alpha", (A1,)), ("beta", (B1,))), {**BASE_A, **BASE_B}, s) is None
               and sorted(s.calls) == [("abc1234", "alpha"), ("def5678", "beta")]), True),
        ("two changed skills each need a fresh baseline of their own",
         reused(alpha + beta, under(("alpha", (A1,)), ("beta", (B1,))), {**BASE_A, **BASE_B}, Asked({"abc1234"})), False),
        ("a baseline needs a measured row from the branch beside it",
         reused(alpha, "Fixes a thing.", BASE_A, Asked(True)), False),
        ("the baseline pasted as the only row is a before with no after",
         reused(alpha, under(("alpha", (A2,))), BASE_A, Asked(True)), False),
        ("a pasted before and after still pass without any baseline", reused(alpha, under(("alpha", (A1, A2))), {}, Asked(False)), True),
        ("a recorded baseline pasted beside a row measured here is a before and an after",
         reused(alpha, under(("alpha", (A2, A1))), BASE_A, Asked(True)), True),
        # Two rows copied out of baselines.md are two "before" rows: nothing here was measured
        # on the branch, so the count alone must not satisfy the gate.
        ("two rows that are both recorded baselines for the scenario are not a before and an after",
         reused(alpha, under(("alpha", (A1, A2))),
                {**BASE_A, metrics_rows(A1)[0]: {"scenario": "alpha", "commit": "abc1234"}}, Asked(True)), False),
        ("three rows that are all recorded baselines for the scenario still fail",
         reused(alpha, under(("alpha", (A1, A2, B1))),
                {**BASE_A, metrics_rows(A1)[0]: {"scenario": "alpha", "commit": "abc1234"},
                 metrics_rows(B1)[0]: {"scenario": "alpha", "commit": "abc1234"}}, Asked(True)), False),
        # A row recorded for another scenario is that scenario's number wearing this one's label.
        ("two rows recorded for another scenario, pasted under this one, are not a before and an after",
         reused(alpha, under(("alpha", (B1, B2))),
                {metrics_rows(B1)[0]: {"scenario": "beta", "commit": "def5678"},
                 metrics_rows(B2)[0]: {"scenario": "beta", "commit": "def5678"}}, Asked(True)), False),
        ("one row recorded for another scenario is no after either, even with a current baseline here",
         reused(alpha, under(("alpha", (B2,))), {**BASE_A, **BASE_B}, Asked(True)), False),
        ("a scenario with no rows at all is not told that its rows are recorded baselines",
         holds("already a recorded baseline" not in (reused(alpha, "Fixes a thing.", BASE_A, Asked(True)) or "")), True),
        ("a failing scenario says when every row pasted under it is a recorded baseline",
         contains(reused(alpha, under(("alpha", (A1, A2))),
                         {**BASE_A, metrics_rows(A1)[0]: {"scenario": "alpha", "commit": "abc1234"}}, Asked(True)),
                  "recorded baseline"), True),
        ("a pasted baseline row alone is one row, and fails when the baseline is stale",
         holds(reused(alpha, under(("alpha", (A2,))), BASE_A, Asked(False)) is not None), True),
        ("baselines with no unchanged_since cannot be proven current, so they do not count",
         reused(alpha, under(("alpha", (A1,))), BASE_A, None), False),
        ("no baselines at all leaves one row failing", reused(alpha, under(("alpha", (A1,))), None, Asked(True)), False),
        ("a scenario with no covers can never prove a baseline current",
         holds(isinstance(answer(FakeGit(), scenario={"id": "alpha", "covers": []}), str)), True),
        ("a stub that answers with a reason string refuses the baseline",
         reused(alpha, under(("alpha", (A1,))), BASE_A, lambda c, r: "because"), False),
        ("the refusal reason reaches the failure message",
         contains(reused(alpha, under(("alpha", (A1,))), BASE_A, lambda c, r: "because"), "baseline at abc1234: because"), True),
        ("a git-failure reason is shown, so a shallow clone is not mistaken for staleness",
         contains(reused(alpha, under(("alpha", (A1,))), BASE_A, make_unchanged_since("0badc0de", FakeGit(ancestor=128))), "exit 128", "fetch full history"), True),
        ("a stale reason names the changed covered file",
         contains(reused(alpha, under(("alpha", (A1,))), BASE_A,
                         make_unchanged_since("0badc0de", FakeGit(diff="skills/dapr-shared/shared-x.md\n"))), "skills/dapr-shared/shared-x.md"), True),
        ("a pasted row whose text is ambiguous across baselines is never the after",
         holds(reused(alpha, under(("alpha", (A2,))), {**BASE_A, **parsed(baselines_md(("alpha", (recorded(B2),)), ("beta", (recorded(B2),))))}, Asked(True)) is not None
               and reused(alpha, under(("alpha", (B2,))), parsed(baselines_md(("alpha", (recorded(B2),)), ("beta", (recorded(B2),)))), Asked(True)) is not None), True),
        ("the failure message points at baselines.md, not commands/",
         contains(reused(alpha, under(("alpha", (A1,))), BASE_A, Asked(False)), "evals/metrics/baselines.md"), True),
        ("no baseline message mentions commands/",
         holds("commands/" not in (reused(alpha, under(("alpha", (A1,))), BASE_A, Asked(False)) or "")), True),
        # The refresh rule: a gated PR appends its own branch row to baselines.md in the same PR,
        # so baseline_rows reads that row back. It names a commit on this branch, not an ancestor
        # of the merge base, and recorded_on_main drops it: it is this PR's "after".
        ("the row this PR appended to baselines.md is its after, with the recorded row as the before",
         reused(alpha, under(("alpha", (A1,))), on_main({**BASE_A, **APPENDED}, "1111111"), Asked(True)), True),
        ("the appended row is no pair when the recorded baseline is stale",
         reused(alpha, under(("alpha", (A1,))), on_main({**BASE_A, **APPENDED}, "1111111"), Asked(False)), False),
        ("a contributor who appended a row is told why the recorded baseline was refused",
         contains(reused(alpha, under(("alpha", (A1,))), on_main({**BASE_A, **APPENDED}, "1111111"), Asked(False)),
                  "baseline at abc1234"), True),
        ("without the merge-base filter the appended row is read back as a baseline and refuses the PR",
         reused(alpha, under(("alpha", (A1,))), {**BASE_A, **APPENDED}, Asked(True)), False),
        ("recorded_on_main drops a row whose commit is not an ancestor of the merge base",
         holds(on_main({**BASE_A, **APPENDED}, "1111111") == BASE_A), True),
        ("recorded_on_main keeps every row recorded on the main line",
         holds(on_main({**BASE_A, **APPENDED}) == {**BASE_A, **APPENDED}), True),
        ("recorded_on_main keeps an ambiguous row, which has no commit to check",
         holds(on_main(parsed(baselines_md(("alpha", (recorded(B2),)), ("beta", (recorded(B2),)))), "abc1234")
               == {metrics_rows(B2)[0]: {"scenario": None, "commit": ""}}), True),
        ("on_this_branch is true only for a commit git says is not an ancestor",
         holds(make_on_this_branch("0badc0de", FakeGit(ancestor=1))("abc1234")
               and not make_on_this_branch("0badc0de", FakeGit(ancestor=0))("abc1234")), True),
        ("on_this_branch keeps a row git cannot judge, one git cannot run for, and one with no commit",
         holds(not make_on_this_branch("0badc0de", FakeGit(ancestor=128))("abc1234")
               and not make_on_this_branch("0badc0de", FakeGit(fail=OSError("no git")))("abc1234")
               and not make_on_this_branch("0badc0de", FakeGit(fail=subprocess.TimeoutExpired("git", 60)))("abc1234")
               and not make_on_this_branch("0badc0de", FakeGit(ancestor=1))("")), True),
        ("on_this_branch asks git exactly the ancestor question",
         holds((g := FakeGit(ancestor=1)) is not None and make_on_this_branch("0badc0de", g)("abc1234")
               and g.calls == [["merge-base", "--is-ancestor", "abc1234", "0badc0de"]]), True),
        # The note for gated paths no scenario covers.
        ("a gated path no scenario covers is named in a note, so the silence is visible",
         contains(uncovered_note(["skills/gamma/SKILL.md"], SCENARIOS), "skills/gamma/SKILL.md", "no scenario covers"), True),
        ("the note counts every uncovered path and names the first five",
         contains(uncovered_note([f"skills/gamma/{n}.md" for n in range(7)], SCENARIOS),
                  "7 changed skill path(s)", "and 2 more"), True),
        ("a covered path is not in the note", holds(uncovered_note(alpha + shared, SCENARIOS) is None), True),
        ("an ungated path is not in the note", holds(uncovered_note(other, SCENARIOS) is None), True),
        # baseline_rows
        ("a missing baselines file is no baselines, not an error",
         holds(baseline_rows(Path(tempfile.gettempdir()) / "no-such-dir-dev-1104" / "baselines.md") == {}), True),
        ("an empty file is no baselines", holds(parsed("") == {}), True),
        ("empty tables are no baselines", holds(parsed(baselines_md(("alpha", ()), ("beta", ()))) == {}), True),
        ("a baseline row is keyed by its ten ported cells and carries scenario and commit",
         holds(parsed(baselines_md(("alpha", (recorded(A2),)))) == BASE_A), True),
        ("the ten-cell key equals the row a contributor pastes",
         holds(list(parsed(baselines_md(("alpha", (recorded(A2),))))) == metrics_rows(A2)), True),
        ("a baselines table with CRLF parses",
         holds(parsed(baselines_md(("alpha", (recorded(A2),))).replace("\n", "\r\n")) == BASE_A), True),
        ("a CRLF baselines table leaves no carriage return on the commit or scenario",
         holds((got := parsed(baselines_md(("alpha", (recorded(A2),))).replace("\n", "\r\n")))
               and all("\r" not in v["commit"] + v["scenario"] for v in got.values())), True),
        ("a scenario heading is lowercased and stripped",
         holds(parsed(baselines_md(("  Alpha  ", (recorded(A2),)))) == BASE_A), True),
        ("rows under each heading keep their own scenario",
         holds({v["scenario"] for v in parsed(baselines_md(("alpha", (recorded(A2),)), ("beta", (recorded(B2, "def5678"),)))).values()} == {"alpha", "beta"}), True),
        ("a ### heading inside a scenario keeps its rows in that scenario",
         holds(parsed(baselines_md(("alpha", ())).replace("| client |", "### notes\n\n| client |", 1) + recorded(A2) + "\n") == BASE_A), True),
        ("a heading for a scenario that no longer exists is tolerated",
         holds(parsed(baselines_md(("retired", (recorded(A2),)))) == {metrics_rows(A2)[0]: {"scenario": "retired", "commit": "abc1234"}}), True),
        ("prose and a short row from an unknown client are tolerated",
         holds(parsed(baselines_md(("alpha", ("| bard | opus |", "Notes: re-measured.")))) == {}), True),
        ("a full-width row with a mistyped client cell is an error naming the file, line and value",
         parse_error(baselines_md(("alpha", (recorded(A2).replace("claude-code", "claud-code", 1),))), "baselines.md", "line", "'claud-code 2.1.3'"), True),
        ("a row under a heading with notes after the id is an error naming the heading",
         parse_error(baselines_md(("create-workflow-java (notes)", (recorded(A2),))), "baselines.md", "create-workflow-java (notes)"), True),
        ("a heading with notes and no rows under it is tolerated", holds(parsed(baselines_md(("alpha (notes)", ()))) == {}), True),
        ("a row recorded twice under the same scenario keeps the later commit",
         holds(parsed(baselines_md(("alpha", (recorded(A2, "abc1234"), recorded(A2, "def5678"))))) == {metrics_rows(A2)[0]: {"scenario": "alpha", "commit": "def5678"}}), True),
        ("a row recorded under two scenarios is ambiguous: no scenario's baseline, but still a recorded row",
         holds(parsed(baselines_md(("alpha", (recorded(A2),)), ("beta", (recorded(A2),)))) == {metrics_rows(A2)[0]: {"scenario": None, "commit": ""}}), True),
        ("a baseline row with only ten cells is an error naming the file",
         parse_error(baselines_md(("alpha", (A2,))), "baselines.md", "14"), True),
        ("a baseline row with a missing cell is an error",
         parse_error(baselines_md(("alpha", (recorded(A2).replace(" | 2026-12-16 |", " |"),))), "baselines.md"), True),
        ("a baseline row with an empty commit is an error",
         parse_error(baselines_md(("alpha", (recorded(A2, ""),))), "baselines.md", "commit"), True),
        ("a baseline row whose commit is not hex is an error",
         parse_error(baselines_md(("alpha", (recorded(A2, "--output=x"),))), "baselines.md", "commit"), True),
        ("a baseline row above any scenario heading is an error",
         parse_error(f"# Baselines\n\n{recorded(A2)}\n", "baselines.md", "heading"), True),
        ("a baselines file that cannot be read is an error naming the file", parse_error(None, "baselines.md"), True),
        ("a baselines file that is not UTF-8 is an error naming the file",
         holds(_not_utf8_error()), True),
        ("no covers pattern's '*' spans a '/' in a tracked file, so git and fnmatch agree on what a scenario covers",
         _star_crossing(), True),
        ("a full-width row with an empty client cell is an error naming the file and line",
         parse_error(baselines_md(("alpha", (recorded(A2).replace("| claude-code 2.1.3 |", "|  |", 1),))), "baselines.md", "line", "''"), True),
        ("the real baselines file parses, and every row names a scenario that exists",
         holds(set(v["scenario"] for v in baseline_rows(REPO / BASELINES).values() if v["scenario"] is not None) <= set(load_scenarios(REPO))), True),
        ("the real baselines file has one table per scenario in file-sort order, with the right columns",
         holds(_real_baselines_shape()), True),
        # make_unchanged_since: the real one, driven by a fake git
        ("unchanged_since is true when git says ancestor and the covered diff is empty", holds(unchanged(FakeGit())), True),
        ("unchanged_since is false when a covered path changed", holds(not unchanged(FakeGit(diff="skills/alpha/SKILL.md\n"))), True),
        ("unchanged_since is false when the commit is not an ancestor of the merge base", holds(not unchanged(FakeGit(ancestor=1))), True),
        ("unchanged_since is false when the ancestor check itself errors", holds(not unchanged(FakeGit(ancestor=128))), True),
        ("unchanged_since is false when the diff errors, even with empty output", holds(not unchanged(FakeGit(diff_rc=128))), True),
        ("unchanged_since is false when git cannot be run", holds(not unchanged(FakeGit(fail=OSError("no git")))), True),
        ("unchanged_since is false for a commit that is not hex", holds(not unchanged(FakeGit(), commit="--output=x")), True),
        ("unchanged_since is false when git rejects a pathspec", holds(not unchanged(FakeGit(diff_rc=128), scenario={"id": "x", "covers": ["skills/x/[**"]})), True),
        ("unchanged_since is false when git times out",
         holds(not unchanged(FakeGit(fail=subprocess.TimeoutExpired("git", 60)))), True),
        ("unchanged_since is false when git output cannot be decoded",
         holds(not unchanged(FakeGit(fail=UnicodeDecodeError("utf-8", b"", 0, 1, "bad")))), True),
        ("unchanged_since needs covers patterns", holds(not unchanged(FakeGit(), scenario={"id": "x"})), True),
        ("a covered shared path changing refuses the baseline although the skill folder is untouched",
         holds(not unchanged(FakeGit(changed=["skills/dapr-shared/shared-x.md"]))), True),
        ("a change outside everything the scenario covers leaves the baseline current",
         holds(unchanged(FakeGit(changed=["skills/beta/SKILL.md", "README.md"]))), True),
        ("a change to the scenario's own skill folder refuses it too",
         holds(not unchanged(FakeGit(changed=["skills/alpha/refs/x.md"]))), True),
        ("unchanged_since runs exactly the ancestor check and the scoped diff",
         holds((g := FakeGit()) is not None and unchanged(g) and g.calls == [
             ["merge-base", "--is-ancestor", "abc1234", "0badc0de"],
             ["diff", "--name-only", "--no-renames", "abc1234", "0badc0de", "--",
              ":(glob)skills/alpha/**", ":(glob)skills/dapr-shared/shared-*"]]), True),
        ("unchanged_since does not diff once the ancestor check fails",
         holds((g := FakeGit(ancestor=1)) is not None and not unchanged(g) and len(g.calls) == 1), True),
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
