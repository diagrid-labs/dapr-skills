# Measuring what a skill run costs

A **scenario** is one fixed piece of work a skill is measured on: an existing eval
case, rerun by hand. `scenarios/` declares them; `baselines.md` records what each
one cost. The comparison gate (`scripts/metrics/check_session_comparison.py`) asks
a pull request that changes a skill for before-and-after numbers from the scenario
that covers it.

Every row is a real session that somebody runs and watches. There is no runner.
This file is how to take one so that the next person gets a comparable number.

## Before you start

Use **Claude Code**. It is the baseline client: it is what every recorded row was
taken with, and the only one whose reader has been checked against real logs in
this repo. `session_metrics.py` also claims to read Codex and GitHub Copilot CLI
logs — those paths come from the upstream repo and nobody has verified them here.
Rows from them are welcome in the tables and block nothing, but they are not a
before-and-after pair with a Claude Code row.

Write `python` on Windows and `python3` on macOS and Linux. Only the commands
below differ; everything else is the same.

## 1. Build a scratch workspace

**Never measure in a checkout of this repo.** The session would read this repo's
`AGENTS.md`, its skills and its git history, and every count would be of that
instead of of the scenario. A run that skipped this step is thrown away, not
corrected — there is no way to subtract the difference afterwards.

Make an empty folder outside the repo. Into it:

1. Copy the whole `skills/` folder to `.claude/skills/`. Copy all of it, not just
   the skill under test: skills read shared files from `dapr-shared` through
   `../dapr-shared/...`, and the review skills read the create skills' REFERENCE
   files. A partial copy measures a skill that cannot find half of itself.
2. Copy the eval case's `files` to the same relative paths they have in this repo.
   The prompts name those paths, so they have to match. For
   `review-determinism-dotnet` that means
   `evals/review-workflow-determinism/files/order-fulfillment-dotnet/...`.

Note the commit you copied from: `git -C <repo> rev-parse --short HEAD`. It goes
in the row, and the gate uses it to decide whether the baseline is still current.

### Make sure you are measuring the skill you think you are

Two ways to measure the wrong version, both of which produce a row that looks
perfectly normal:

- **A stale copy.** Build the scratch workspace fresh for every measurement, from
  a clean checkout at the commit you are recording. Never reuse yesterday's
  scratch folder, and never copy from a worktree with uncommitted edits — the
  commit in the row would then describe something the session did not read. If
  `git status` in the repo is not clean, either commit first or measure elsewhere.
- **An installed plugin shadowing the copy.** If `dapr-skills` is installed in
  Claude Code from the marketplace, the session can load *that* version instead of
  your copy — a published release, not your working tree, and usually an older one.

  The row tells you which one was loaded: the `plugin` cell prints `-` for a copied
  working tree and a version number such as `1.35.0` for an installed plugin. If
  you meant to measure the working tree and see a version, the run is void.

### Measure under a clean profile

Rather than uninstalling anything, point Claude Code at an empty config directory
for the measurement:

```shell
CLAUDE_CONFIG_DIR=<scratch>/.cfg claude        # macOS and Linux
$env:CLAUDE_CONFIG_DIR="<scratch>\.cfg"; claude   # Windows PowerShell
```

That profile has no plugins, no user settings and no personal `CLAUDE.md`, so none
of them is loaded into the session or counted. This matters for more than the
plugin: a user-level `CLAUDE.md` is prompt text in every session, so two people
measuring the same scenario on their own profiles produce `tokens in` figures that
differ by whatever each of them happens to keep there, and neither number is about
the skill.

`session_metrics.py` reads `CLAUDE_CONFIG_DIR` too, so set it for the measuring
command as well and `--latest` finds the session.

A fresh profile has no credentials, so the first session in it asks you to sign
in. Sign in — a copy of your credentials file is a second copy of a secret on
disk, and the sign-in is once per profile, not once per measurement. Keep the
profile beside the scratch workspace and reuse it for that scenario's runs.

## 2. Run one arm, alone

Type nothing in the measuring session before the scenario prompt. Pre-flight
checks belong in a different terminal: anything typed first counts under
`user turns`, which then reads as questions the skill asked, and its output sits
in the session's context for every request that follows.

Start Claude Code in the scratch folder. Paste the scenario's prompt — the one
belonging to the `eval` id in the scenario file, read from its `prompt_source` —
and let the session finish. Then stop.

One arm per session. Not the control and the variant, not the run and its grading,
not two scenarios back to back. `session_metrics.py` counts everything the session
did, including every subagent, so a session that does two things reports their sum
and the number means nothing.

## 3. Take the row

From the scratch folder, as soon as the session ends:

```shell
python <repo>/scripts/metrics/session_metrics.py --latest
```

`--latest` means the newest session **for the current directory**, so it has to be
run from the scratch folder, not from the repo.

**Check the row before you keep it.** Two cells say whether you measured what you
think you measured:

- **`skills` must name the skill and a non-zero byte count.** `none (0)` means the
  session never loaded the skill — it answered out of its own knowledge, or the
  copy in step 1 was wrong. The numbers are real but they are not a measurement of
  this skill. Throw the run away.
- **`user turns` should be 0.** The column counts typed prompts *after the first*
  plus questions the agent asked you — every one of them a wait on a person. A
  clean one-shot run is 0. A higher number is not an invalid row, it is a worse
  result: the skill needed hand-holding to do the scenario. Record it and say so
  in the grading. For the review scenarios it is also a direct check on the eval's
  own expectation that the skill does not ask a scope clarifying question.
- **`plugin` must be `-`** when you are measuring a copied working tree. A version
  number there means an installed plugin was loaded instead of your copy, and the
  row describes a published release.

Provenance for a working-tree run comes from the `commit` column in
`baselines.md`, which is why step 1 insists the checkout be clean.

For a scenario whose skill builds a project, warm the toolchain cache first —
Maven's `~/.m2`, NuGet's package cache, uv's — and say so beside the row. A
first build that downloads a dependency tree adds minutes to `wall time` and
nothing to the other columns, so a cold row and a warm row are not comparable
on time even though every other cell is.

## How much a row varies

The same scenario, measured twice on one commit with one client and one model,
came out at 963,203 tokens in and 570,957 — about 70% apart, with wall time
4m 13s against 1m 53s. Nothing failed in either run.

So one row is a sample, not a measurement of the skill, and a before-and-after
pair that differs by less than this says nothing about the change that produced
it. When a comparison matters, measure twice. When a pull request's pair shows a
difference that would change a decision, measure again before acting on it.

The `failed` column will not warn you about this. It counts tool calls that
returned an error, not commands that failed inside a successful call: a `cd` that
failed in a `;`-chained command, with the rest of the chain still running, leaves
the column reading 0.

### Scenarios that start the app

A `create-*` scenario builds the project and runs it under `dapr run`. If a port
it wants is taken, the session spends its turns getting the app up instead of on
the scenario, and those turns land in the row like any other work.

Before such a run, check that nothing is holding the ports and that none of them
is reserved:

```shell
dapr list
netstat -ano | grep -E ':(8080|3500|3555|50001) .*LISTEN'
netsh interface ipv4 show excludedportrange protocol=tcp   # Windows
```

On Windows the last one matters most. Reserved ranges are not in use and nothing
shows up in `netstat`, yet a bind inside them fails: on this machine TCP
50000-50059 is reserved and Dapr's default gRPC port is 50001.

Throw the run away if the session retried `dapr run`, killed a process to free a
port, or went looking at `netsh` or `netstat` after a failed start. The row is
real work honestly counted; it is just not work the skill asked for, and nobody
reading `baselines.md` later can tell the difference.

## 4. Grade it, in a different session

Open a second session, give it the eval case's `expectations` and what the first
session produced, and record whether it met them.

Cost and score are separate measurements and the gate only carries cost. A cheaper
arm that stopped meeting the expectations is a worse arm, and nothing in the table
will tell you that — only the grading will.

## 5. Record it

Append one row to the scenario's table in [`baselines.md`](baselines.md). The file
is append-only: add rows, never edit or delete them. Past the ten measured columns,
fill in the client version, the model, the commit from step 1, and today's date. A
row without those cannot be reproduced and is not evidence.

## Using a baseline in a pull request

When the gate asks for rows and `baselines.md` already holds one for that scenario,
measured at a commit where nothing the scenario covers has changed, you only need
to measure your branch. Paste that one row under a `### Scenario: <scenario-id>`
heading in the pull request description; the gate finds the baseline itself.

Say in the description which baseline row you are comparing against and the commit
it was taken at. The gate does not need it — a reviewer does, because otherwise the
description shows one number where they expect two.

If the gate refuses the baseline it says why: stale, not an ancestor of the merge
base, or git could not answer. Each has a different fix, and the message names
which one it was.
