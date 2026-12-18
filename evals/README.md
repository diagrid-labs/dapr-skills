# Skill evals

Test prompts and checks for every task skill in [`skills/`](../skills), in the [skill-creator](https://github.com/anthropics/skills/tree/main/skill-creator) `evals.json` format.

## Layout

```text
evals/
├── <skill-name>/
│   ├── evals.json      # 3-5 evals: happy path, variants, edge case
│   └── files/          # input fixtures (projects to review or migrate), when needed
└── triggering/
    └── queries.json    # which skill fires, across this plugin and diagrid
```

- The evals live here, **not** inside `skills/<skill-name>/`, because installers (`npx skills`, the Claude Code and Copilot plugins) copy whole skill folders. Keeping evals out of them means users never install test fixtures, some of which contain deliberately broken code.
- `files` paths in `evals.json` are relative to the **repository root**.
- `dapr-shared` has no evals: it is a support skill that other skills read files from, not a skill that is invoked.
- `triggering/` is a different kind of check — see [Triggering check](#triggering-check) below. The per-skill evals grade what a skill *produces*; the triggering check grades which skill *fires*.

## evals.json

```json
{
  "skill_name": "review-workflow-determinism",
  "evals": [
    {
      "id": 1,
      "name": "dotnet-seeded-violations",
      "prompt": "Review the workflow in this project for determinism problems",
      "expected_output": "Report with DWF-DET-001 and DWF-DET-002 ...",
      "files": ["evals/review-workflow-determinism/files/dotnet-orders/"],
      "expectations": ["Report contains DWF-DET-002 for Guid.NewGuid() at Workflows/OrderWorkflow.cs", "..."]
    }
  ]
}
```

Each eval has a realistic `prompt`, a human-readable `expected_output`, and objectively checkable `expectations` that a grader verifies against the produced files, the final message, and the transcript.

## Running the evals

Use the skill-creator skill in Claude Code, for example:

> Use the skill-creator to run the evals in `evals/review-workflow-determinism/evals.json` against `skills/review-workflow-determinism`.

The skill-creator runs each prompt with and without the skill in a scratch workspace, grades the expectations, and opens a viewer with the outputs and a benchmark.

Notes:

- Run evals from a scratch folder, not from the repository root, so scaffolding skills don't create projects inside this repo.
- For evals with `files`, copy the fixture into the scratch folder first and point the prompt at the copy, so review skills see a project root and migration skills can't modify the fixture.
- The `Tool use` expectation in the review evals grades the run under test, not the harness. Copying the fixture into the scratch folder and saving the report use a shell and `Write`, and are excluded. Reading the project must use Read, Grep and Glob only: `cat` or `grep` through a shell fails the expectation. If a session has no Grep tool, fall back to Read and Glob instead of a shell.
- Review skills may ask the user a clarifying question during a review (scope, deployment target). Evals run non-interactively, so a question counts as unanswered and the checklist's default applies. Do not grade an eval on whether a question was asked.
- `migrate-workflow-typescript` needs a git repository: after copying `files/order-service/`, run `git init` and make one commit in the copy, because the skill checks for a clean working tree and creates a migration branch.
- `review-agent-memory/files/helpdesk-dotnet` intentionally fails `dotnet build`/`restore` with `NU1605` (package downgrade). That is the seeded `DAG-MEM-006` violation; the other .NET fixtures build.
- `create-pubsub-*` and `add-pubsub-*` have four evals each (one per subscription type plus an edge case); `add-pubsub-java` adds two more (Spring Security, Spring Boot 3 stop).
- The `review-pubsub-*` fixtures contain deliberate violations marked `SEED <rule id>`; the `clean-*` fixtures must produce no critical or warning findings.
- The .NET `add-pubsub-dotnet` fixtures build; `inventory-service` is used for a hash check.
- `operate-workflow` evals test behaviour, not failure scenarios: asking before acting, attributing findings, not treating an empty result as proof, not retrying a permanent refusal. The command output in each prompt was captured from Dapr 1.19.3 (self-hosted and on kind) on 2026-12-11, with ages edited and columns trimmed to fit the prompt, so the evals need no running Dapr.
- Scaffolding and prerequisite evals need the prerequisites from the main [README](../README.md) (.NET 10, Python/uv, Node.js, Dapr CLI, Docker). Agent evals that run the generated app also need an LLM provider key.

## Triggering check

[`triggering/queries.json`](triggering/queries.json) checks **which** skill fires for a request when both this plugin and [diagrid](https://github.com/diagridio/diagrid-ai) are installed. Five skill pairs across the two plugins overlap (workflow scaffolding, from-diagram, agent scaffolding and durability, determinism, activity idempotency; diagrid merged `diagrid-agent-scaffold` and `diagrid-agent-harness` into `diagrid-agent-durability`, as read from `origin/main` 4c97d4a on 2026-12-18), plus one boundary inside this plugin (`create-diagram` draws a diagram, `create-workflow-from-diagram` turns one into workflow code), and skill triggering is decided by the `description` front matter — Claude Code namespaces skill *names* per plugin, but defines no precedence when two descriptions match the same request.

The per-skill evals cannot catch a mis-route, because they assume the right skill already ran.

To run it, follow the `method` array in the file: collect the `description:` field from every SKILL.md in **both** plugins, give a model those descriptions and nothing else, and ask which single skill it would invoke per query. Give it no hint of the expected answer — the `expect` values are for you to compare against afterwards. Watch the confidence ratings as well as the verdicts: a medium-confidence answer that still matched `expect` is an early warning that two descriptions are drifting together.

To build the prompt, run `node scripts/triggering-prompt.mjs <path to diagrid skills dir>`. It prints the instructions, every skill description from this repo (as `dapr-skills:`) and from the given directory (as `diagrid:`), and the numbered queries, with only the query text: no `expect`, `accept`, `rationale` or `baseline` values, so you can paste it to a fresh model as is.

Re-run it when:

- any `description` in this repo changes, especially on the five overlapping skills;
- `diagrid` publishes a release, since that half of the wording lives in a repository we do not control;
- you add a skill whose purpose is close to one of theirs.

Read the diagrid descriptions from a fresh `origin/main` with `git show` (for example `git -C <clone> fetch` then `git -C <clone> show origin/main:skills/<name>/SKILL.md`), not from the local marketplace cache. On 2026-11-13 that cache sat at 0.6.1 against an 0.8.1 remote, so running it as written would have graded two-version-old wording. Check the remote's `.claude-plugin/plugin.json` version first and clone read-only rather than pulling the cache, which would change an installed plugin.

Update the top-level `baseline` block with the date, model and result whenever the outcome changes.

Each query also carries its own `baseline` object, `{date, picked, confidence}`, from the last baseline run, separate from the top-level `baseline` block.

- `picked` holds the answer in the form the runs give it: `plugin:skill-name`, `AMBIGUOUS` or `NONE`. It is a single value when all three runs agree, otherwise a three-element array in run order.
- Comparison: `AMBIGUOUS (...)` compares as `AMBIGUOUS`. The candidate list is commentary, is not stored in `picked` and is not part of the comparison, because a baseline compared that way would not be comparable with this one.
- `confidence` has three elements, one per run in run order.
- Majority: the answer given by at least two of the three runs, which is what the pass rule below compares against.
- No majority: the query has no stable reference. It is excluded from the moved/not-moved count, whatever the after arm answers, and does not block the merge. Record it in the `result` of the top-level `baseline` block for that run, naming the query and its three answers, and investigate it separately, since two descriptions may be drifting together. Its own `picked` stays the three-element array.

### Pass rule for a description change

A change that moves a skill's wording, or the language choice inside a skill, is judged against the baseline like this:

- Run the check three times per arm (before and after the change), on the same model on the same day, against the diagrid commit pinned in `baseline.diagrid_version`. One run cannot separate a routing change from run-to-run variance: the 2026-12-11 baseline scored 24 of 29 and then 21 of 29 with no description changes.
- A query counts as **moved** only when its answer changes in at least two of the three runs, compared with the baseline arm's majority answer. A query with no baseline majority is skipped here; see the Triggering check above for what to do with it instead.
- A drop in confidence on a query that still matches `expect` goes in the `result` of the top-level `baseline` block as an early warning, and does not block the merge.
- A confirmed move blocks the merge until it is understood: either the wording is fixed, or the new route is judged correct and `expect` is updated with the reason. It does not mean shipped and noted.
