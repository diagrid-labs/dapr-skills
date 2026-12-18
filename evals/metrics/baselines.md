# Session metric baselines

Measured sessions for each scenario, recorded on `main`. A pull request that changes a skill may use one of these rows as its "before" when every path the scenario covers is unchanged since the commit the row was measured at; `scripts/metrics/check_session_comparison.py` checks that. This file is append-only: add rows, never edit or delete them. Paste the ten metrics columns from `session_metrics.py --latest`, then fill in client version, model, commit and date.

`create-workflow-python` has two rows, measured on the same commit, client and model within an hour of each other: 963,203 tokens in against 570,957, and 4m 13s against 1m 53s. The same scenario measured twice varies by about 70%. Read a single before-and-after pair with that in mind — a difference smaller than this says nothing about the change that produced it — and prefer a repeat measurement to a confident reading of one pair. Neither run failed: the slower one ran one shell command that failed and recovered, which is not enough to account for the gap.

The second `create-workflow-java` row reads 3 under `user turns`, and the skill did not ask three questions. Three shell commands were typed in that session before the scenario prompt, checking ports; the column counts typed prompts after the first, so pre-flight checks land in it. Run pre-flight checks in another terminal: they also put their output in the session's context, which the token counts then include.

The `create-workflow-java` rows were measured with the Maven cache already holding the Spring Boot 4.0.8 and Dapr 1.19.1 trees. A build that downloads them instead adds minutes to `wall time` and nothing to the other columns, so warm the toolchain cache before measuring any scenario that builds, and compare `wall time` only between rows that were.

A pull request the gate applies to appends its own branch ("after") row here, in the same pull request, so the next one has a fresh baseline. That row names a commit on the branch, not an ancestor of the merge base, so the gate does not read it back as a recorded baseline: it still counts as the pull request's own measurement.

## create-workflow-dotnet

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-code 2.1.348 | claude-opus-5-5 | - | 482,104 | 10,352 | 7 | 9 / 0 / 0 / 0 | 0 | create-workflow-dotnet (9,431) | 2m 05s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.348 | claude-opus-5-5 | - | 680,114 | 12,421 | 9 | 13 / 0 / 0 / 1 | 0 | create-workflow-dotnet (9,389) | 2m 33s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |

## create-workflow-java

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-code 2.1.348 | claude-opus-5-5 | - | 681,029 | 12,854 | 9 | 14 / 0 / 0 / 0 | 0 | create-workflow-java (11,346) | 2m 21s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.348 | claude-opus-5-5 | - | 632,241 | 13,447 | 10 | 10 / 0 / 0 / 0 | 3 | create-workflow-java (11,383) | 4m 17s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |

## create-workflow-python

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-code 2.1.348 | claude-opus-5-5 | - | 963,203 | 11,593 | 12 | 15 / 0 / 0 / 0 | 0 | create-workflow-python (10,240) | 4m 13s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.348 | claude-opus-5-5 | - | 570,957 | 9,888 | 8 | 11 / 0 / 0 / 0 | 0 | create-workflow-python (10,183) | 1m 53s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |

## operate-stuck-workflow

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-code 2.1.348 | claude-opus-5-5 | - | 218,934 | 2,036 | 4 | 4 / 0 / 0 / 0 | 0 | operate-workflow (8,968) | 0m 29s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.348 | claude-opus-5-5 | - | 218,306 | 2,026 | 4 | 3 / 0 / 0 / 0 | 0 | operate-workflow (8,988) | 0m 27s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |

## review-determinism-dotnet

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-code 2.1.347 | claude-opus-5-5 | - | 225,375 | 2,530 | 4 | 7 / 0 / 0 / 0 | 0 | review-workflow-determinism (3,784) | 0m 26s | 2.1.347 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.348 | claude-opus-5-5 | - | 227,004 | 3,427 | 4 | 12 / 0 / 0 / 0 | 0 | review-workflow-determinism (3,821) | 0m 30s | 2.1.348 | claude-opus-5-5 | 147c3c6 | 2026-12-16 |
| claude-code 2.1.349 | claude-opus-5-5 | - | 227,009 | 2,835 | 4 | 10 / 0 / 0 / 0 | 0 | review-workflow-determinism (4,034) | 0m 22s | 2.1.349 | claude-opus-5-5 | cb1eac4 | 2026-12-18 |
