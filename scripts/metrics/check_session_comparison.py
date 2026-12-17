#!/usr/bin/env python3
"""Fail a pull request that changes skills without a before-and-after session comparison.

A skill change can quietly make a skill slower: an extra question, a serial call,
a longer skill. The evals grade correctness only, so the PR description must carry
two rows from scripts/metrics/session_metrics.py, one measured on main and one on
the branch, for the scenario the change affects. Scenarios live in
evals/metrics/scenarios/*.json; each row goes under a '### Scenario: <id>' heading
in the description. A scenario with a recorded baseline in evals/metrics/baselines.md needs
only the branch row, when nothing the scenario covers has changed since the baseline's commit. A
changed skill path that no scenario covers needs no rows at all; the gate prints a note naming it,
because rows from an unrelated scenario would measure nothing about the change. This
gate only checks that the rows are there and under the right scenario. A reviewer judges the numbers.

Run: PR_BODY="..." python3 scripts/metrics/check_session_comparison.py [base-ref]
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from session_metrics import CLIENTS, COLUMNS  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
GATED_PREFIXES = ("skills/",)
ROWS_NEEDED = 2
# Seconds any one git call may take. Every git call the gate makes passes it.
GIT_TIMEOUT = 60
SCENARIO_DIR = Path("evals") / "metrics" / "scenarios"
BASELINES = Path("evals") / "metrics" / "baselines.md"
# The cells a baselines.md row has after the ported COLUMNS.
BASELINE_EXTRA = ["client version", "model", "commit", "date"]
SCENARIO_ID = re.compile(r"[a-z0-9][a-z0-9-]*")
COMMIT = re.compile(r"[0-9a-fA-F]{7,40}")
# '## create-workflow-java' in baselines.md. strip() and \s*$ keep a CRLF carriage return off the id.
BASELINE_HEADING = re.compile(r"^##\s+(.*?)\s*$")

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


def baseline_rows(path: Path) -> dict[str, dict]:
    """Recorded baseline rows from evals/metrics/baselines.md: row text to {"scenario", "commit"}.

    A baselines.md row is a ported row (COLUMNS) plus BASELINE_EXTRA cells. The key is its first
    len(COLUMNS) cells, normalized the way metrics_rows normalizes a pasted row, so a row copied
    from a PR description looks up directly. Rows sit under '## <scenario-id>' headings.

    A missing file is no baselines. A file that exists but cannot be trusted raises ScenarioError,
    naming it: unreadable or not UTF-8, a row of a known client without exactly
    len(COLUMNS) + len(BASELINE_EXTRA) cells, a row with no heading above it, or a commit cell
    that is not 7 to 40 hex digits. Tolerated, because they cannot make a row count wrongly:
    prose, rows from an unknown client, and headings for scenarios that no longer exist.
    A row recorded twice under one scenario keeps the later commit. A row text found under two
    scenarios is ambiguous: it is kept as {"scenario": None, "commit": ""}, which no scenario's
    baseline lookup matches, but which still marks the text as a recorded row and so never an "after".

    Also raised, so a hand-appended row cannot vanish silently: a row of the right width whose first
    cell is not a known client, and a row under a heading that is not a plain scenario id.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise ScenarioError(f"{path.name}: cannot read it ({exc})") from exc
    found: dict[str, dict] = {}
    ambiguous: set[str] = set()
    current = None
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        heading = BASELINE_HEADING.match(line)
        if heading:
            current = heading.group(1).lower() or None
            continue
        if re.match(r"^#{1,2}(\s|$)", line):
            current = None
            continue
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        where = f"{path.name} line {number}"
        client = (cells[0].split(maxsplit=1) or [""])[0]
        width = len(COLUMNS) + len(BASELINE_EXTRA)
        if client not in ROW_CLIENTS:
            # The header and divider rows are not data. A full-width row under a scenario heading
            # whose client is unknown is a typo in a hand-appended row, which would otherwise vanish.
            if current is not None and len(cells) == width and cells[0] != COLUMNS[0] and not (cells[0] and set(cells[0]) <= set("-: ")):
                raise ScenarioError(f"{where}: the client cell {cells[0]!r} is not a known client ({', '.join(sorted(ROW_CLIENTS))})")
            continue
        if len(cells) != len(COLUMNS) + len(BASELINE_EXTRA):
            raise ScenarioError(
                f"{where}: a baseline row needs {len(COLUMNS) + len(BASELINE_EXTRA)} cells "
                f"({len(COLUMNS)} metrics, then {', '.join(BASELINE_EXTRA)}), found {len(cells)}"
            )
        if current is None:
            raise ScenarioError(f"{where}: a baseline row needs a '## <scenario-id>' heading above it")
        if not SCENARIO_ID.fullmatch(current):
            raise ScenarioError(f"{where}: the heading {current!r} is not a plain scenario id, so its rows would match no scenario")
        commit = cells[len(COLUMNS) + BASELINE_EXTRA.index("commit")]
        if not COMMIT.fullmatch(commit):
            raise ScenarioError(f"{where}: the commit cell must be 7 to 40 hex digits, found {commit!r}")
        key = " | ".join(cells[: len(COLUMNS)])
        if key in found and found[key]["scenario"] != current:
            ambiguous.add(key)
        found[key] = {"scenario": current, "commit": commit}
    return {k: ({"scenario": None, "commit": ""} if k in ambiguous else v) for k, v in found.items()}


def make_unchanged_since(merge_base: str, run=None) -> Callable[[str, dict], bool | str]:
    """The unchanged_since the gate passes to verdict, bound to this PR's merge base.

    unchanged_since(commit, scenario) takes the scenario's whole record and answers True only when
    the commit is an ancestor of the merge base and none of the scenario's `covers` patterns,
    as git :(glob) pathspecs, differs between that commit and the merge base. covers is what makes
    a PR need a scenario's rows, so it is also what makes a baseline stale. Anything else returns
    a reason string (never True), including git failing, timing out, rejecting a pathspec or not
    running: a baseline that cannot be proven current is not current.
    run(args) returns (exit code, stdout) and is injected so tests need no repository.

    :(glob) is not fnmatch: there '*' does not cross '/', here (and in required_scenarios) it does.
    """
    run = run or _run_git

    def unchanged_since(commit: str, scenario: dict) -> bool | str:
        covers = scenario.get("covers")
        if not COMMIT.fullmatch(commit):
            return f"commit {commit!r} is not a commit hash"
        if not isinstance(covers, list) or not covers or not all(isinstance(c, str) and c for c in covers):
            return "the scenario lists no covers patterns to compare"
        try:
            # Exit 0 is an ancestor, 1 is not, anything else is an error: only 0 will do.
            code, _ = run(["merge-base", "--is-ancestor", commit, merge_base])
            if code == 1:
                return "its commit is not an ancestor of the merge base (a branch cut from an older main, or a force-push)"
            if code != 0:
                return f"git could not check its commit (exit {code}); a shallow clone lacks it, so fetch full history"
            # --no-renames, so a file moved out of a covered path still lists its old path.
            code, out = run(["diff", "--name-only", "--no-renames", commit, merge_base, "--", *(f":(glob){c}" for c in covers)])
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return f"git failed ({type(exc).__name__})"
        if code != 0:
            return f"git could not compare the covered paths (exit {code})"
        changed = out.split()
        if changed:
            more = f" and {len(changed) - 3} more" if len(changed) > 3 else ""
            return f"files this scenario covers changed since its commit: {', '.join(changed[:3])}{more}"
        return True

    return unchanged_since


def make_on_this_branch(merge_base: str, run=None) -> Callable[[str], bool]:
    """A test for a baseline row's commit: True only when git says it is NOT an ancestor of the
    merge base, which means the row was appended by this pull request rather than recorded on main.

    run(args) returns (exit code, stdout) and is injected so tests need no repository.
    Everything else answers False, so the row stays a recorded baseline: a commit that is an
    ancestor (exit 0), one git cannot judge (any other exit code, a timeout, git not running) and
    a commit cell that is not hex. Keeping a row can only make the gate stricter — a kept row
    cannot be an "after", and the same git trouble makes unchanged_since refuse it as a "before".
    """
    run = run or _run_git

    def on_this_branch(commit: str) -> bool:
        if not COMMIT.fullmatch(commit):
            return False
        try:
            # Exit 1 is git's definite "not an ancestor"; 0 is an ancestor, anything else an error.
            code, _ = run(["merge-base", "--is-ancestor", commit, merge_base])
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
        return code == 1

    return on_this_branch


def recorded_on_main(baselines: dict[str, dict], on_this_branch: Callable[[str], bool]) -> dict[str, dict]:
    """The baseline rows that were recorded on the main line, without the ones this branch appended.

    baseline_rows reads evals/metrics/baselines.md as the pull request leaves it, and the refresh
    rule asks a gated pull request to append its own branch row to that file. Read back, that row
    would be a recorded baseline, disqualify itself as the "after" and refuse the pull request that
    followed the rule. A row appended here names a commit on this branch, which is not an ancestor
    of the merge base; a genuine baseline names a commit on the main line, which is.

    A row whose ancestry git cannot settle is kept, and so is an ambiguous row (one text under two
    scenarios, recorded with no commit): keeping a row bars it from being an "after", which is the
    fail-closed answer.
    """
    return {k: v for k, v in baselines.items() if not v["commit"] or not on_this_branch(v["commit"])}


def _run_git(args: list[str]) -> tuple[int, str]:
    done = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, errors="replace", timeout=GIT_TIMEOUT)
    return done.returncode, done.stdout


def required_scenarios(paths: list[str], scenarios: dict[str, dict]) -> dict[str, set[str]]:
    """For each gated changed path a scenario covers, the scenarios whose rows would satisfy it:
    any one will do.

    A path no scenario covers (a new skill, a deleted one) is left out, and so requires nothing:
    most skill folders have no scenario, and asking those changes for rows only teaches
    contributors to run the cheapest scenario twice and paste rows that measure nothing about the
    change. uncovered_paths names them instead, so the silence is visible rather than accidental.
    """
    needed = {}
    for path in touches_gated(paths):
        matching = {sid for sid, rec in scenarios.items() if any(fnmatch.fnmatchcase(path, pat) for pat in rec["covers"])}
        if matching:
            needed[path] = matching
    return needed


def uncovered_paths(paths: list[str], scenarios: dict[str, dict]) -> list[str]:
    """The gated changed paths that no scenario covers, sorted. They require no rows."""
    covered = required_scenarios(paths, scenarios)
    return [p for p in touches_gated(paths) if p not in covered]


def uncovered_note(paths: list[str], scenarios: dict[str, dict]) -> str | None:
    """A note naming the gated paths no scenario covers, or None when every one is covered.

    The gate prints this on a pass as well as a failure: a change that needs no rows should say
    so out loud, so that a skill folder nobody has written a scenario for is visibly unmeasured
    rather than quietly waved through.
    """
    uncovered = uncovered_paths(paths, scenarios)
    if not uncovered:
        return None
    shown = ", ".join(uncovered[:5]) + (f" and {len(uncovered) - 5} more" if len(uncovered) > 5 else "")
    return (
        f"note: no scenario covers {len(uncovered)} changed skill path(s), so this change needs no "
        f"session rows for {'it' if len(uncovered) == 1 else 'them'}: {shown}.\n"
        f"Add a scenario in {SCENARIO_DIR.as_posix()}/ to measure that skill."
    )


def scenario_sections(body: str) -> tuple[dict[str, list[str]], dict[str, str]]:
    """Rows under each scenario heading keyed by lowercased id, and each id as first typed."""
    sections: dict[str, list[str]] = {}
    typed: dict[str, str] = {}
    current, level, fenced = None, 0, False
    for line in body.splitlines():
        text = line.strip()
        # Any fence marker toggles the state, both ways: a nested fence re-opens a closed block,
        # and a block opened with ``` and closed with ~~~ (or the other way) toggles on both lines.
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


def verdict(
    paths: list[str],
    body: str,
    scenarios: dict[str, dict] | None = None,
    baselines: dict[str, dict] | None = None,
    unchanged_since: Callable[[str, dict], bool | str] | None = None,
) -> str | None:
    """None when the PR passes, else why it fails.

    With scenarios, every gated path a scenario covers needs ROWS_NEEDED distinct rows under that
    scenario's heading; a gated path no scenario covers needs nothing (see required_scenarios,
    and uncovered_note, which names those paths). Without scenarios, ROWS_NEEDED distinct rows
    anywhere do.
    baselines (from baseline_rows) and unchanged_since(commit, scenario record) -> True, or False
    or a reason string when refused, let one row
    under the heading stand with a recorded baseline for the same scenario, see scenario_verdict.
    Both are ignored without scenarios.
    """
    touched = touches_gated(paths)
    if not touched:
        return None
    if scenarios is not None:
        return scenario_verdict(paths, body, scenarios, baselines, unchanged_since)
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


def current_baseline(sid: str, scenarios: dict[str, dict], baselines, unchanged_since) -> tuple[bool, list[str]]:
    """Whether a recorded baseline for scenario sid, and no other scenario, is provably current, and
    why each one that is not was refused.

    Current means unchanged_since(its commit, the scenario's record) is True; any other answer
    (False or a reason string) refuses it. Without unchanged_since nothing can be proven.
    """
    mine = {b["commit"] for b in (baselines or {}).values() if b["scenario"] == sid}
    if not mine:
        return False, []
    if unchanged_since is None:
        return False, ["no way to check a baseline against git was given"]
    reasons = []
    for commit in sorted(mine):
        answer = unchanged_since(commit, scenarios[sid])
        if answer is True:
            return True, []
        reasons.append(f"baseline at {commit[:7]}: {answer if isinstance(answer, str) else 'the covered files changed since it'}")
    return False, reasons


def scenario_verdict(
    paths: list[str],
    body: str,
    scenarios: dict[str, dict],
    baselines: dict[str, dict] | None = None,
    unchanged_since: Callable[[str, dict], bool | str] | None = None,
) -> str | None:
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
    recorded = baselines or {}
    current: dict[str, tuple[bool, list[str]]] = {}
    no_after: set[str] = set()

    def satisfied(sid: str) -> bool:
        have = rows.get(sid, [])
        # The rows that could be this branch's "after". Any row already recorded in baselines.md
        # is a measurement taken on the main line, so it is a "before", never the "after" — a row
        # recorded for another scenario is that scenario's number wearing this one's label, not a
        # fresh measurement. This runs before the count test, so rows copied out of baselines.md
        # are "before" rows however many are pasted. A row this pull request appended to
        # baselines.md is not among them: recorded_on_main dropped it.
        after = [r for r in have if r not in recorded]
        if after and len(have) >= ROWS_NEEDED:
            return True
        if have and not after:
            # Rows were pasted and every one of them is a recorded baseline, which the failure
            # message says: "best found: 2" would otherwise read as a contradiction.
            no_after.add(sid)
        # Short of a pasted pair. A recorded baseline for this scenario can be the "before" when
        # it is provably current. Asked even when there is no "after" at all, so that a refused
        # baseline's reason always reaches the failure message.
        if sid not in current:
            current[sid] = current_baseline(sid, scenarios, recorded, unchanged_since)
        return bool(after) and current[sid][0]

    # Paths that want the same scenarios are reported together.
    unmet: dict[frozenset[str], list[str]] = {}
    for path, acceptable in required_scenarios(paths, scenarios).items():
        if not any(satisfied(sid) for sid in acceptable):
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
        for sid in wanted:
            if sid in no_after:
                lines.append(
                    f"    every row pasted under {sid} is already a recorded baseline in "
                    f"{BASELINES.as_posix()}, so none of them measures this branch"
                )
            lines.extend(f"    {why}" for why in current.get(sid, (False, []))[1])
    return (
        "Skill files changed, and the PR description has no before-and-after pair for the scenario they affect:\n\n"
        + "\n".join(lines)
        + f"\n\nScenarios that exist: {known}.\n\n"
        "Run the scenario's prompt once on main and once on this branch (evals/metrics/scenarios/<scenario-id>.json\n"
        "names the eval to run), then paste both rows, the output of\n"
        "`python3 scripts/metrics/session_metrics.py --latest`, under a heading\n"
        "`### Scenario: <scenario-id>`, labelled main and branch. A row pasted under two scenarios\n"
        "counts for neither, and the same row pasted twice counts once.\n\n"
        "evals/metrics/README.md is how to take a row that counts: a session that measures a\n"
        "checkout of this repo, or that never loaded the skill, is thrown away rather than corrected.\n\n"
        "If evals/metrics/baselines.md holds a row for the scenario, measured at a commit where every path the scenario covers\n"
        "matches this PR's base, you can paste only the branch row; that baseline is the before.\n"
        "A baseline for another scenario, or one taken before a path that scenario covers changed, does not count.\n\n"
        "Editing the description re-runs this check; re-running the job does not see the new text."
    )


def git(*args: str) -> str:
    # Timed out like _run_git: a hung git here would hang the job until the workflow limit.
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True, timeout=GIT_TIMEOUT).stdout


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
    except subprocess.TimeoutExpired:
        print(f"cannot diff against {base}: git took longer than {GIT_TIMEOUT} seconds", file=sys.stderr)
        return 1

    try:
        scenarios = load_scenarios(REPO)
    except ScenarioError as exc:
        print(f"cannot load the session scenarios: {exc}", file=sys.stderr)
        return 1
    baselines, unchanged_since = None, None
    if touches_gated(changed):
        try:
            baselines = baseline_rows(REPO / BASELINES)
        except ScenarioError as exc:
            print(f"cannot load the recorded baselines: {exc}", file=sys.stderr)
            return 1
        # baselines.md is read as this PR leaves it, because a PR that repairs a malformed file
        # must be judged on the repaired copy. So drop the rows this branch appended: the refresh
        # rule asks a gated PR to append its branch row, and that row is its "after", not a baseline.
        baselines = recorded_on_main(baselines, make_on_this_branch(merge_base))
        unchanged_since = make_unchanged_since(merge_base)
    note = uncovered_note(changed, scenarios)
    if note:
        print(note)
    problem = verdict(changed, body, scenarios, baselines, unchanged_since)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    print("no session comparison required, or both rows present")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
