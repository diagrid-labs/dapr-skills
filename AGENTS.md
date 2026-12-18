# AGENTS.md

This repository contains skill definitions for building Dapr Workflow applications and durable AI agent applications that run on Dapr Workflow. The skills follow the [Agent Skills specification](https://agentskills.io/home) and can be used with any compatible AI coding assistant.

## Repository structure

- `skills/` — Skill files organized by language/framework
  - `dapr-shared/` — Support skill holding shared content referenced by multiple skills (prereq checks, component YAMLs, tool templates, observability, running instructions). It has its own `SKILL.md` so it installs next to the other skills.

### Workflow skills

  - `check-prereq-dotnet/SKILL.md` — Skill for checking .NET prerequisites
  - `check-prereq-aspire/SKILL.md` — Skill for checking .NET Aspire prerequisites
  - `check-prereq-python/SKILL.md` — Skill for checking Python prerequisites
  - `check-prereq-java/SKILL.md` — Skill for checking Java (JDK 17+, Maven) prerequisites
  - `create-workflow-dotnet/SKILL.md` — Skill for creating Dapr Workflow apps with .NET
  - `create-workflow-dotnet/REFERENCE.md` — Detailed reference examples for the .NET skill
  - `create-workflow-python/SKILL.md` — Skill for creating Dapr Workflow apps with Python
  - `create-workflow-python/REFERENCE.md` — Detailed reference examples for the Python skill
  - `create-workflow-java/SKILL.md` — Skill for creating Dapr Workflow apps with Java and Spring Boot 4.0 (Maven, Dapr Spring Boot starter; alpha in the SDK)
  - `create-workflow-java/REFERENCE.md` — Detailed reference examples for the Java skill
  - `create-workflow-typescript/SKILL.md` — Skill for creating a Dapr building-blocks app (Workflow, service invocation, pub/sub, bindings, jobs, state, secrets) with TypeScript
  - `create-workflow-typescript/REFERENCE.md` — Detailed reference examples for the TypeScript skill
  - `migrate-workflow-typescript/SKILL.md` — Skill for migrating an existing TypeScript/Node.js application to Dapr incrementally
  - `migrate-workflow-typescript/REFERENCE.md` — Detection heuristics, infra-to-component mapping, and verified before/after code for the migration skill
  - `add-workflow-dotnet/SKILL.md` — Skill for adding Dapr Workflow to an existing ASP.NET Core project (plain or Aspire) after a plan the user approves
  - `add-workflow-dotnet/REFERENCE.md` — Detection heuristics, plan template, edit recipes and run-doc template for the add skill
  - `add-workflow-java/SKILL.md` — Skill for adding Dapr Workflow to an existing Spring Boot 4.0 Maven project after a plan the user approves
  - `add-workflow-java/REFERENCE.md` — Detection heuristics, plan template, edit recipes and run-doc template for the Java workflow add skill
  - `create-workflow-aspire/SKILL.md` — Skill for creating Dapr Workflow apps with Aspire
  - `create-workflow-aspire/REFERENCE.md` — Detailed reference examples for the Aspire skill
  - `create-workflow-from-diagram/SKILL.md` — Skill for scaffolding a Dapr Workflow app from a diagram image (PNG/JPG/GIF/WebP) or a BPMN 2.0 XML file, in Go, Python, .NET, Java, or JavaScript
  - `create-workflow-from-diagram/REFERENCE.md` — Detailed reference for the diagram skill (IR, input paths, per-language notes)
  - `review-workflow-determinism/SKILL.md` — Skill for reviewing existing workflow code for non-determinism hazards
  - `review-workflow-determinism/REFERENCE.md` — Detailed reference and worked example for the determinism review skill
  - `review-workflow-activity/SKILL.md` — Skill for reviewing existing activity code for idempotency, error handling, and convention issues
  - `review-workflow-activity/REFERENCE.md` — Detailed reference and worked example for the activity review skill
  - `review-workflow-management/SKILL.md` — Skill for reviewing the HTTP management endpoints exposed for Dapr Workflows
  - `review-workflow-management/REFERENCE.md` — Detailed reference and worked example for the management endpoint review skill
  - `operate-workflow/SKILL.md` — Skill for troubleshooting and operating workflow runs on a running local or Kubernetes Dapr installation with the Dapr CLI
  - `operate-workflow/REFERENCE.md` — `dapr workflow` and `dapr scheduler` command reference, the consequence of each state-changing command, and what each of the four diagnosis questions can return

### Agent skills

  - `check-prereq-agent-python/SKILL.md` — Prerequisites for Python agents (`dapr-agents` SDK or a `diagrid` framework wrapper)
  - `check-prereq-agent-dotnet/SKILL.md` — Prerequisites for .NET agents (Microsoft Agent Framework on Dapr Workflow)
  - `create-agent-python/SKILL.md` — Skill for creating durable agent apps in Python
  - `create-agent-python/REFERENCE.md` — Detailed reference examples for the Python agent skill
  - `create-agent-dotnet/SKILL.md` — Skill for creating durable agent apps in .NET
  - `create-agent-dotnet/REFERENCE.md` — Detailed reference examples for the .NET agent skill
  - `review-agent-tools/SKILL.md` — Skill for reviewing agent tool definitions (idempotency, descriptions, payload size, exception handling)
  - `review-agent-tools/REFERENCE.md` — Detailed reference and worked example for the tool review skill
  - `review-agent-memory/SKILL.md` — Skill for reviewing agent memory and state-store configuration
  - `review-agent-memory/REFERENCE.md` — Detailed reference and worked example for the memory review skill
  - `review-agent-orchestration/SKILL.md` — Skill for reviewing multi-agent pub/sub conventions, loop safety, and port assignment
  - `review-agent-orchestration/REFERENCE.md` — Detailed reference and worked example for the orchestration review skill
  - `review-agent-observability/SKILL.md` — Skill for reviewing agent tracing, metrics, and structured logging
  - `review-agent-observability/REFERENCE.md` — Detailed reference and worked example for the observability review skill

### Pub/sub skills

  - `create-pubsub-dotnet/SKILL.md` — Skill for creating Dapr pub/sub apps in .NET (dapr run or Aspire; declarative, programmatic or streaming subscriptions)
  - `create-pubsub-dotnet/REFERENCE.md` — Detailed reference examples for the .NET pub/sub create skill
  - `create-pubsub-python/SKILL.md` — Skill for creating Dapr pub/sub apps in Python (FastAPI with dapr run; declarative, programmatic or streaming subscriptions)
  - `create-pubsub-python/REFERENCE.md` — Detailed reference examples for the Python pub/sub create skill
  - `create-pubsub-java/SKILL.md` — Skill for creating Dapr pub/sub apps in Java with Spring Boot 4.0 (dapr run; declarative, programmatic or streaming subscriptions)
  - `create-pubsub-java/REFERENCE.md` — Detailed reference examples for the Java pub/sub create skill
  - `add-pubsub-dotnet/SKILL.md` — Skill for adding Dapr pub/sub to an existing ASP.NET Core project (plain or Aspire) after a plan the user approves
  - `add-pubsub-dotnet/REFERENCE.md` — Detection heuristics, plan template, edit recipes and run-doc template for the .NET pub/sub add skill
  - `add-pubsub-python/SKILL.md` — Skill for adding Dapr pub/sub to an existing Python FastAPI app after a plan the user approves
  - `add-pubsub-python/REFERENCE.md` — Detection heuristics, plan template, edit recipes and run-doc template for the Python pub/sub add skill
  - `add-pubsub-java/SKILL.md` — Skill for adding Dapr pub/sub to an existing Spring Boot 4.0 Maven project after a plan the user approves
  - `add-pubsub-java/REFERENCE.md` — Detection heuristics, plan template, edit recipes and run-doc template for the Java pub/sub add skill
  - `review-pubsub-publishing/SKILL.md` — Skill for reviewing Dapr pub/sub publishing code in .NET, Python and Java (swallowed publish failures, pub/sub names, content types, client lifetime, bulk publish, payload size)
  - `review-pubsub-publishing/REFERENCE.md` — Detailed reference and worked example for the pub/sub publishing review skill
  - `review-pubsub-subscriptions/SKILL.md` — Skill for reviewing Dapr pub/sub subscriptions and handlers (declarative, programmatic and streaming: CloudEvent handling, response statuses, idempotency, dead-letter handling, duplicate subscriptions)
  - `review-pubsub-subscriptions/REFERENCE.md` — Detailed reference and worked example for the pub/sub subscriptions review skill
  - `review-pubsub-components/SKILL.md` — Skill for reviewing Dapr pub/sub configuration (components, Subscription files, resiliency, dapr.yaml and Aspire AppHost wiring: secrets, scopes, dead-letter retry policies, app-id and port collisions)
  - `review-pubsub-components/REFERENCE.md` — Detailed reference and worked example for the pub/sub components review skill

### Diagram skills

  - `create-diagram/SKILL.md` — Skill for drawing Dapr architecture diagrams as SVG (and optional PNGs) in the docs.dapr.io style
  - `create-diagram/REFERENCE.md` — Design rules, the layout method, the scene contract, a worked example and traps
  - `create-diagram/API.md` — The engine API: every builder and its options
  - `create-diagram/examples/` — Worked example scenes (`.mjs`), each exported by a test
  - `create-diagram/topics/` — Specialised topics SKILL.md says when to open: Mermaid, matching an existing diagram, API blocks and the HTTP call, custom brand marks, slides
  - `create-diagram/scripts/setup.mjs` — Copies the engine into the user's `diagrams/` folder, refreshes it and optionally installs Chromium
  - `create-diagram/engine/` — The diagram engine derived from dapr/docs (modules, `tokens.json`, icons, fonts, `VERSION`); see [Refreshing the diagram engine](#refreshing-the-diagram-engine)
  - `create-diagram/engine/NOTICE`, `engine/LICENSE-APACHE-2.0` — Attribution and licence for the engine, inside `engine/` so setup copies them into every project

## Usage

**Verify your environment (user-invoked only):**

The `check-prereq-xxx` skills (`check-prereq-dotnet`, `check-prereq-aspire`, `check-prereq-python`, `check-prereq-java`, `check-prereq-agent-python`, `check-prereq-agent-dotnet`) are opt-in and must **only** be run when the user explicitly asks for them (e.g., "check prerequisites for .NET", "verify Aspire environment", "check my Java setup for Dapr"). Do **NOT** run them automatically as part of, or before, a `create-workflow-xxx`, `create-agent-xxx` or `create-pubsub-xxx` invocation — they are separate, user-invoked skills, not an implicit pre-step.

**Build a new workflow application:**

Run the appropriate `create-workflow-xxx` skill to scaffold the project: `create-workflow-dotnet`, `create-workflow-aspire`, `create-workflow-python`, `create-workflow-java` or `create-workflow-typescript` from a text spec, or `create-workflow-from-diagram` from an image or BPMN file (output language: Go, Python, .NET, Java, or JavaScript). `create-workflow-typescript` differs from the others: it scaffolds a Workflow whose activities also exercise service invocation, pub/sub, bindings, jobs, state, and secrets, rather than a workflow-only app. Each skill lists the prerequisites it expects to be installed and assumes they are already in place.

**Migrate an existing application to Dapr:**

Run `migrate-workflow-typescript` on an existing TypeScript/Node.js application — it is not a scaffolder. It reads the codebase first (no changes), maps existing service calls, messaging, scheduled jobs, secrets, and state access onto Dapr building blocks, presents a Migration Assessment Report for approval, and only then applies confirmed changes one integration point at a time, verifying after each with the project's own build/test commands. It works on a dedicated git branch and never commits or pushes unless the user opts into per-step commits. This is a fundamentally different kind of skill from the `create-workflow-xxx` family: it never assumes a fixed scenario and never rewrites whole files.

**Add Dapr Workflow to an existing project:**

Run `add-workflow-dotnet` on an existing ASP.NET Core project (net8.0, net9.0 or net10.0, optionally inside an Aspire solution). It inspects the solution, shows an Add Workflow Plan for approval, then adds `Dapr.Workflow`, the Dapr wiring, the workflow and its activities, and the management endpoints with targeted edits, building after each step and running the existing tests at the end. It never changes git state and writes a `DAPR-WORKFLOW.md` instead of editing the README.

Run `add-workflow-java` on an existing Spring Boot 4.0 project built with Maven, single-module or multi-module (Spring MVC; Gradle and WebFlux are not supported). It works the same way: a plan for approval, then the `dapr-spring-bom` and `dapr-spring-boot-starter`, the Dapr wiring, the workflow and its activities, and the management endpoints with targeted edits, running `mvn -q -DskipTests package` after each step and `mvn -q test` at the end. It also writes a `DAPR-WORKFLOW.md`.

**Build a new agent application:**

Run `create-agent-python` or `create-agent-dotnet` to scaffold a durable agent app. `create-agent-python` covers the native [`dapr-agents`](https://github.com/dapr/dapr-agents) SDK and the [`diagrid`](https://pypi.org/project/diagrid/) framework wrappers; `create-agent-dotnet` covers [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/) running on Dapr Workflow via [`Diagrid.AI.Microsoft.AgentFramework`](https://www.nuget.org/packages/Diagrid.AI.Microsoft.AgentFramework). Both support a single agent and a coordinator + specialists topology.

**Build a new pub/sub application:**

Run `create-pubsub-dotnet`, `create-pubsub-python` or `create-pubsub-java` to scaffold a publisher and subscriber app (`dapr run`, or Aspire for .NET; Python uses FastAPI; Java uses Spring Boot 4.0). The role (publisher, subscriber or both) and the subscription type are asked once; declarative is the default, followed by programmatic and streaming.

**Add pub/sub to an existing project:**

Run `add-pubsub-dotnet`, `add-pubsub-python` or `add-pubsub-java` on an existing project (.NET: ASP.NET Core, plain or Aspire; Python: FastAPI only; Java: Spring Boot 4.0 with Maven and Spring MVC, single-module or multi-module). They inspect it, show a plan for approval, and then apply targeted edits, keeping the subscription type the project already uses. They never change git state and write a `DAPR-PUBSUB.md` instead of editing the README.

**Draw a diagram:**

Run `create-diagram` to draw a Dapr architecture diagram from a description, a Mermaid flowchart or an image (a sketch or an existing diagram to redraw). It needs Node.js 22+, copies the engine into a `diagrams/` folder in the user's project (or another name if `diagrams/` belongs to something else), writes one scene file per diagram and exports an SVG. Chromium (optional) adds light and dark PNGs: the `@playwright/test` package (about 13 MB) goes into the diagrams folder and the browser (about 150 MB) downloads once to the per-user Playwright cache. It is not a workflow scaffolder: for diagram to workflow code use `create-workflow-from-diagram`.

**Review an existing workflow application** (run any combination, in any order):

- `review-workflow-determinism` — flags non-deterministic constructs in workflow bodies that would break replay.
- `review-workflow-activity` — flags idempotency, error-handling, and convention issues inside activities.
- `review-workflow-management` — checks the HTTP management surface (start, status, terminate, pause, resume, raise-event, purge) against the canonical shape used by the `create-workflow-*` skills.

**Troubleshoot or operate running workflows:**

Run `operate-workflow` against a running Dapr installation, local (`dapr run`) or Kubernetes. It lists instances, reads their history, the Scheduler reminders that will wake them and the sidecar logs, then names the cause and proposes the CLI commands that fix it. It runs a command that changes state (terminate, rerun, raise-event, purge, Scheduler deletes) only after the user confirms that command, and never edits application code. It needs the Dapr CLI 1.18+, plus `kubectl` for Kubernetes.

**Review an existing agent application** (run any combination, in any order):

- `review-agent-tools` — flags idempotency, description quality, unbounded returns, and swallowed exceptions in tool functions.
- `review-agent-memory` — checks `actorStateStore: "true"` on the workflow store, memory-class appropriateness, and secret handling for LLM API keys.
- `review-agent-orchestration` — checks multi-agent pub/sub topic conventions, loop bounds, agent-registry wiring, and port collisions.
- `review-agent-observability` — checks tracing configuration, sampling rate, structured logging, and trace propagation on outbound calls.

**Review an existing pub/sub application** (run any combination, in any order):

- `review-pubsub-publishing` — flags swallowed publish failures, wrong pub/sub names, content types, client lifetime, bulk-publish partial failures and payload size.
- `review-pubsub-subscriptions` — flags CloudEvent handling, response statuses, idempotency, dead-letter handling and duplicate subscriptions across types.
- `review-pubsub-components` — checks pub/sub components, Subscription files, resiliency policies and `dapr.yaml`/Aspire wiring (inline secrets, scopes, app-id and port collisions).

Rule ids use the prefixes `DPS-PUB-NNN`, `DPS-SUB-NNN` and `DPS-CFG-NNN`.

All review skills are read-only (`Read`, `Grep`, `Glob` only), emit a structured report defined by `skills/dapr-shared/review-report-format.md`, and use stable rule ids: `DWF-DET-NNN`, `DWF-ACT-NNN`, `DWF-MGT-NNN` for workflow reviews; `DAG-TOOL-NNN`, `DAG-MEM-NNN`, `DAG-ORCH-NNN`, `DAG-OBS-NNN` for agent reviews; `DPS-PUB-NNN`, `DPS-SUB-NNN`, `DPS-CFG-NNN` for pub/sub reviews.

## Repository prerequisites

All skills require:

- [Docker](https://www.docker.com/products/docker-desktop/) or [Podman](https://podman.io/docs/installation)
- [Dapr CLI](https://docs.dapr.io/getting-started/install-dapr-cli/) (version 1.18+)
- Optional: [Diagrid Dapr Dev Dashboard](https://github.com/diagridio/dev-dashboard) to inspect workflow runs, sidecars, components and logs locally. The `create-*` skills check whether it is installed (`diagrid-dev-dashboard --version`) without ever stopping, and end with a tip to install or start it.

### .NET skills

- [.NET 10 SDK](https://dotnet.microsoft.com/en-us/download)
- C# language server support (for code diagnostics)

### .NET Aspire skills

- [.NET 10 SDK](https://dotnet.microsoft.com/en-us/download)
- [Aspire CLI](https://aspire.dev/get-started/install-cli/)
- C# language server support (for code diagnostics)

### Python skills

- Python 3.12+ for workflow skills, Python 3.11–3.13 for agent skills — [download Python](https://www.python.org/downloads/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Python language server support (for code diagnostics)
- `add-pubsub-python` accepts Python 3.10+ in existing projects

### Java skills

- JDK 17+ — [download a JDK](https://adoptium.net/)
- [Maven 3.9+](https://maven.apache.org/download.cgi)
- Spring Boot 4.0 (Dapr Java SDK 1.19); the Spring Boot integration is alpha in the SDK

### TypeScript skills

- Node.js 22+ (LTS) — [download Node.js](https://nodejs.org/en/download)
- TypeScript language server support (for code diagnostics)

### Agent skills (both languages)

- At least one LLM provider: an `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY` environment variable, or a local [Ollama](https://ollama.com/) instance on `http://localhost:11434`.
- Python agent projects accept Python 3.11–3.13 (the `diagrid` distribution requires `>=3.11,<3.14`).

## Guidelines for skill files

- Skill files are Markdown documents in `skills/<skill-name>/SKILL.md`
- Each skill directory should also include a `REFERENCE.md` with full code examples and detailed explanations
- Skill front-matter fields: `name`, `description` and optionally `allowed-tools` — nothing else (the support skill `dapr-shared` additionally hides itself, see Cross-CLI checks). `allowed-tools` lists no wildcard shell tools (`Bash`, `Bash(dotnet:*)`) and no `mcp__` tools; exact commands such as `Bash(uname -s)` are fine. Other keys (`model`, `disable-model-invocation`, ...) mean different things in Claude Code, Codex CLI and Copilot CLI.
- Each skill should include sections for: prerequisite checks, project setup, folder structure, verify, and a final message
- Use `<PlaceholderName>` syntax for values the user should replace (e.g., `<ProjectName>`, `<ProjectNamespace>`)
- Code examples should be complete and runnable, not snippets
- The SKILL.md file should be minimal; detailed code examples belong in `REFERENCE.md`
- Include "Key points" sections after code examples to explain important concepts
- Skills must perform all prerequisite checks before creating any files
- Skills must be able to work on MacOS, Linux, and Windows environments.
- Shared content goes in `skills/dapr-shared/`; SKILL.md and REFERENCE.md files reference it as `../dapr-shared/<file>` to avoid duplication. Do not reference files outside the `skills/` folder from skill files — installers copy only the `skills/<name>/` folders.
- Every folder under `skills/` must contain a `SKILL.md` whose `name` equals the folder name and that has a `description`.
- Run `node scripts/validate-skills.mjs` (and `node --test "scripts/test/*.test.mjs"` when changing the scripts) before committing skill changes; CI runs both.

## Pub/sub placeholder contract

The pub/sub skills build an application from the domain the user describes. Every template is written against the placeholder vocabulary in `skills/dapr-shared/pubsub-placeholders.md`, and there is no default scenario: when a prompt names no domain, the skill asks. `scripts/validate-skills.mjs` enforces this with four checks (`scripts/lib/pubsub-validation.mjs`, unit-tested in `scripts/test/pubsub-validation.test.mjs`):

- **no sample domain in instructions** — order-processing identifiers (`OrderPlaced`, `OrdersTopic`, `handle_order_event`, …) may appear only after a `## Worked example` heading. Adding one to an instruction means the file has stopped being a template.
- **placeholders are defined and used** — every placeholder a pub/sub file uses is defined in the vocabulary, and every defined placeholder is used. Project and infrastructure placeholders (`<solution-path>`, `<app-id>`, `<route-prefix>`, …) are exempt via that family's `localPlaceholders` set in `scripts/lib/family-validation.mjs` (`FAMILIES`), which is where every vocabulary check now lives; `scripts/lib/pubsub-validation.mjs` only re-exports it.
- **templates link the placeholder vocabulary** — a `dapr-shared` pub/sub template that uses placeholders points at `pubsub-placeholders.md`.
- **pubsub: CEL matches cast with int()** — a routing `match` comparing `event.data.<field>` with a number wraps the field in `int()`. `double()` is rejected too: it fires, but mixing the two routes inconsistently across a project.
- **evals: manifests are well-formed** — each `evals/<skill>/evals.json` is valid JSON, names its folder, numbers cases from 1, and gives every case the six keys and at least one expectation.

## Authoring checks

`scripts/validate-skills.mjs` enforces these rules (`scripts/lib/authoring-validation.mjs`). The first three apply to every `create-*` skill; the last is repo-wide:

- **create skills verify their output** — a `## Verify` section that runs, not shows, and includes a command that compiles or builds. `create-workflow-from-diagram` is exempt in `BUILD_EXEMPT` because it deliberately runs no builds.
- **create skills declare Write and Edit** — a skill that constrains `allowed-tools` must declare the tools it writes files with.
- **create skills point at their review skills** — so a user who scaffolds a project discovers the audit skills.
- **shared reference files are linked** — no Markdown file under `dapr-shared/references/` is unreferenced by any skill. (Non-Markdown files there are not checked.)

## Cross-CLI checks

The skills install into Claude Code, Codex CLI and Copilot CLI. `scripts/lib/frontmatter-validation.mjs` (unit-tested in `scripts/test/frontmatter-validation.test.mjs`) enforces:

- **frontmatter keys** — only `name`, `description`, `allowed-tools`. Support skills (`SUPPORT_SKILLS`, today `dapr-shared`) may also set `disable-model-invocation: true` and `user-invocable: false`, which Claude Code and Copilot CLI honour.
- **support skills are hidden** — `dapr-shared` also ships `agents/openai.yaml` with `policy.allow_implicit_invocation: false`, the only way to stop Codex CLI selecting it. The check fails if any of the three settings is missing.
- **allowed-tools** — no wildcard shell tools and no MCP tools.
- **description budget** — descriptions are always in context, and Codex budgets its whole skill list at about 8,000 characters and shortens descriptions first. Keep each description to 400 characters (hard limit `MAX_DESCRIPTION_CHARS`) and the total at most `MAX_TOTAL_DESCRIPTION_CHARS`, which sits 100 characters above the current total (the headroom test in `scripts/test/frontmatter-validation.test.mjs` checks that) and below the 8,000 target. It was raised from 7,000 for the Java add skills (`add-workflow-java`, `add-pubsub-java`), and again when TypeScript was named in the three `review-workflow-*` descriptions and then in the two `review-pubsub-*` code-review descriptions, instead of trimming other descriptions, because trimming existing descriptions for the Java create skills caused routing regressions in the triggering check. Lead with the verb ("Creates ...", "Reviews ...") instead of "This skill ...".
- **description YAML** — a description is an unquoted YAML value, so it must not contain `: `. Rephrase it.
- **description similarity** — two descriptions that read alike compete for the same trigger. The hard limit (`MAX_DESCRIPTION_SIMILARITY`) sits just above the language twins; other pairs above the 50% target print a `WARN`. After changing a description, re-run the triggering check in `evals/README.md`.

Lower the `MAX_*` constants whenever descriptions get shorter. Raise `MAX_TOTAL_DESCRIPTION_CHARS` only when the descriptions cannot fit without trimming trigger phrases from others — a new skill, or a language added to skills that already exist, which has to be named in their descriptions for the language-coverage check to pass: set it to the new total plus 100, keep it under the 8,000 target, and say why in the commit message.

- **emphasis boosters** — `scripts/lib/booster-validation.mjs` counts standalone upper-case boosters (`DO NOT`, `IMPORTANT`, `CRITICAL`, `ALWAYS`, `NEVER`, `MUST`) outside fenced code blocks, so prescription drift shows up between cost measurements instead of a year later. Files over `TARGET_BOOSTERS_PER_FILE` print a `WARN` and the repository total prints as `INFO`; neither fails the build. `TARGET_BOOSTERS_TOTAL` sits just above the current total, and the ratchet test in `scripts/test/booster-validation.test.mjs` keeps it within 20 of it. Lower it whenever the total drops; raise it only with a reason in the commit message. It stays advisory until an ablation study says a booster is worth removing — promoting it to a hard limit is then a one-line change. `NEVER` and `ALWAYS` are counted but appear nowhere today; the point is noticing them arrive.

Placeholder vocabularies are per family (`scripts/lib/family-validation.mjs`, `FAMILIES`): pub/sub uses `dapr-shared/pubsub-placeholders.md`, workflow uses `dapr-shared/workflow-placeholders.md`. Adding a family means adding a row there, not a second copy of the checks.

## Review report counts

Every review skill's `Found:` line must equal the findings printed beneath its section headings. `scripts/validate-skills.mjs` enforces this for the example reports in the review skills' documentation (`reviews: example Found: lines match their findings`, from `scripts/lib/review-validation.mjs`), because an example whose counts drift teaches the error to the model that patterns off it. The rule itself lives in `skills/dapr-shared/review-report-format.md`: write the sections first, count the bullets, then copy the four numbers into the line.

When adding a placeholder, define it in the vocabulary in the same change, or the build fails.

## Refreshing the diagram engine

The engine in `skills/create-diagram/engine/` comes from the newest dapr/docs release branch. To refresh it:

1. Copy the kept modules from that branch: `engine`, `shapes`, `icons`, `apis`, `app`, `services`, `brands`, `cards`, `flow`, `export`, `measure-bbox`, `measure-ink` and `render-png`. Merge, do not overwrite: `browser.mjs`, `font-guard.mjs`, `hash.mjs`, `measure-labels.mjs` and `paths.mjs` are local additions, and `export.mjs` and `render-png.mjs` carry local changes.
2. Regenerate the colour tokens: `node scripts/diagram-tokens.mjs <path to _tokens.scss>`.
3. Re-apply the local changes: the Java mark is removed, the Python mark is the CC0 Simple Icons mark with `--d-brand-python` (`C` gets a `pythonBrand: 'var(--d-brand-python)'` entry after `redisBrand`, and `brands.mjs` tints the mark with `C.pythonBrand`), `label()` and `note()` have no `halo` option (no stroked copy under the text), the export writes one themed SVG, paths resolve from the project, and Chromium loads through `browser.mjs`. `export.mjs` flags scenes changed since the last Chromium export (`staleWithoutBrowser`, using `hash.mjs`) and prints the font-check and fonts-missing lines through `fallbackFontReport`; `render-png.mjs` imports `sha256` from `hash.mjs`; `font-guard.mjs` has `probePins` and `fallbackFontReport`.
4. Set `skill` in `engine/VERSION` to the current plugin version (`setup.mjs` compares it) and update `source` there and in `engine/NOTICE` with the branch and commit.
5. Run `node --test "scripts/test/*.test.mjs"` and `node scripts/validate-skills.mjs`.

## Refreshing the metrics scripts

`scripts/metrics/` holds `session_metrics.py`, `check_session_comparison.py` and their tests, copied from `diagridio/diagrid-ai` (`scripts/session_metrics.py`, `scripts/check_session_comparison.py` and the two matching `test_` files, branch `main`). `.github/workflows/session-comparison.yml` is a fifth ported file, from `.github/workflows/session-comparison.yaml` there. `NOTICE` records the commit and the copy date; `LICENSE-APACHE-2.0` is the source's licence. To refresh them:

1. Copy the five files from the newest `main` commit. "Byte for byte" is measured against what git stores, which is LF: this repo has `core.autocrlf=true`, so a working-tree copy holds CRLF on Windows and a diff against a freshly fetched source file shows every line as changed until the CRs are stripped. Then re-apply the local changes in steps 2 to 4.
2. `session_metrics.py` and its test: `dapr-skills` joins the `diagrid|catalyst-ai` alternation in `PLUGIN_VERSION` and `PLUGIN_SKILL`, with the comment line above them. Leave `PLUGIN_TOOL` alone. The `test_dapr_skills_plugin_path` checks stay in the test file.
3. `check_session_comparison.py` and its test. Every local change is one row of the table below; work down it and tick each one off. The code's own docstrings carry the detail — the table says which symbol to read and what the refresh must not drop.

   | Symbol or behaviour | Why it is local | What a refresh must preserve |
   |---|---|---|
   | `REPO` | The file sits in `scripts/metrics/`, not `scripts/`. | Three `parent`s up. |
   | `GATED_PREFIXES` | This repo has no `commands/` folder. | `("skills/",)`. |
   | Paths and wording in the docstring and the messages | The source's paths and its "skills or commands" do not fit this repo. | Every `scripts/` path reads `scripts/metrics/`; the module docstring says "skills" where the source says "skills or commands"; the failure message says "skill file(s)" where the source says "skill or command file(s)". No message — the scenario one and the baselines paragraph included — mentions `commands/`. The scenario message also points at `evals/metrics/README.md`, which the source has no counterpart for. |
   | `GIT_TIMEOUT`, and `git()` passing it | A hung git in the merge-base step would hang the job until the workflow limit; `_run_git` already had a timeout. | `git()` and `_run_git` both pass `timeout=GIT_TIMEOUT`; `_run_git` also passes `errors="replace"`; `main` catches `subprocess.TimeoutExpired` beside `CalledProcessError` and returns 1. |
   | Scenario routing: `SCENARIO_DIR`, `SCENARIO_HEADING`, `ANY_HEADING`, `ScenarioError`, `load_scenarios`, `required_scenarios`, `uncovered_paths`, `uncovered_note`, `scenario_sections`, `rows_by_scenario`, `scenario_verdict` | No counterpart in the source, which asks only for two rows anywhere in the description. | All of them, and the module docstring rewritten for scenarios. `load_scenarios` keeps raising on a missing or empty scenario folder, bad JSON, a missing `id` or `covers`, and a duplicate id. `scenario_sections` keeps its fence-tracking comment: any fence marker toggles the state, so a nested fence, and a block opened with one marker and closed with the other, both toggle it wrongly, in either direction. |
   | `verdict`'s third parameter, `scenarios` | The source's `verdict` takes two arguments. | Defaulted to `None`, which keeps the source's rows-anywhere behaviour; an empty dict is not `None` and fails closed, through `scenario_verdict`'s "no scenarios are defined" refusal. `main` loads the scenarios, prints a `ScenarioError` and returns 1. A refresh must not put the source's two-argument `verdict` back. |
   | The uncovered-path rule, in `required_scenarios` and `uncovered_note` | Most skill folders here have no scenario, so asking those changes for rows only teaches contributors to run the cheapest scenario twice and paste rows that measure nothing about the change. | A gated path no scenario covers requires nothing and is left out of `required_scenarios`; `main` prints `uncovered_note`, naming those paths, on a pass as well as a failure. Do not restore the source-era "any one scenario's rows will do" fallback. |
   | Recorded baselines: `BASELINES`, `BASELINE_EXTRA`, `COMMIT`, `SCENARIO_ID`, `BASELINE_HEADING`, `baseline_rows`, `current_baseline`, the `Callable` import, the gate docstring's baselines sentence, the failure message's baselines paragraph | No counterpart in the source. | All of them. The rule they serve: one row under the scenario heading plus a recorded baseline for the same scenario counts as a pair, when `unchanged_since(commit, scenario)` is true. |
   | What `baseline_rows` refuses | A hand-appended row that silently vanishes would weaken the gate without anyone noticing. | It keeps raising on an unreadable or non-UTF-8 file, a row with the wrong cell count, a row above any heading, a commit cell that is not 7–40 hex digits, a full-width row whose client cell is not a known client, and a row under a heading that is not a plain scenario id; a missing file stays no baselines; a row recorded twice under one scenario keeps the later commit; an ambiguous row (one text under two scenarios) stays `{"scenario": None, "commit": ""}`, so a pasted copy is never an "after". A malformed `baselines.md` fails every skill pull request, including ones that paste two rows and use no baseline, because `main` loads it before judging; that is deliberate for a gate, so when a check is red with "cannot load the recorded baselines", fix the file named in the message. |
   | `verdict`'s fourth and fifth parameters, `baselines` and `unchanged_since` | Both are part of the local baseline rule. | Both defaulted to `None` and passed on to `scenario_verdict`. |
   | `make_unchanged_since`, and the `unchanged_since(commit, scenario_record)` it returns | Staleness has to be judged by the same thing that decides which pull requests need rows. | It takes the scenario's whole record, not a skill name, and returns `True` or else a reason string that `current_baseline` puts in the failure message; only `is True` counts. Current only when `git merge-base --is-ancestor <commit> <merge-base>` exits 0 and `git diff --name-only --no-renames <commit> <merge-base> -- :(glob)<pattern> ...`, one `:(glob)` pathspec per `covers` entry, exits 0 with no output. Any other exit code, a timeout, a decoding error, git failing to run, empty `covers`, and a commit that is not hex all refuse it. Judge staleness by the scenario's own `covers` list, never by `skills/<skill>/` alone. |
   | `:(glob)` is not `fnmatch` | The gate matches `covers` twice, once through git and once through Python. | A `*` does not cross `/` in git but does in `required_scenarios`. Every pattern in the five scenarios selects the same tracked files under both today, so keep a new pattern's `*` within one path segment; the `_star_crossing` case checks it. |
   | The `satisfied` rule inside `scenario_verdict` | Rows copied out of `baselines.md` are "before" rows and say nothing about the branch, whichever scenario they were recorded under. | Any pasted row that is already a recorded baseline is a "before", never the "after" — one recorded for another scenario included, because that is that scenario's number wearing this one's label — and that test runs **above** the row count, so it applies to the two-row path as well as the one-row path. A row this pull request appended to `baselines.md` is not one of them: `recorded_on_main` drops it first, which is what keeps the rule from refusing an honest "after". `current_baseline` is asked even when no pasted row can be the "after", so a refused baseline's reason always reaches the failure message, and a scenario every one of whose pasted rows is a recorded baseline is told so. |
   | `make_on_this_branch` and `recorded_on_main` | The refresh rule has a gated pull request append its branch row to `baselines.md` in the same pull request, and `baseline_rows` reads that file as the pull request leaves it, so without this the contributor's own row would disqualify itself as the "after". | `main` filters the parsed baselines through `recorded_on_main(..., make_on_this_branch(merge_base))` before calling `verdict`. A row is dropped only when git says its commit is definitely not an ancestor of the merge base (exit 1); an ancestor (exit 0), anything git cannot judge, and a row with no commit are kept, because keeping a row only makes the gate stricter. Do not instead read `baselines.md` at the merge base: that deadlocks the pull request that repairs a malformed one. |
   | `main`'s baselines wiring | — | It loads `evals/metrics/baselines.md` only when a gated path changed, turns a `ScenarioError` from it into exit 1, and builds both `unchanged_since` and `on_this_branch` from the merge base. |
   | The test file: `commands/` | This repo gates only `skills/`. | The `commands/` cases are dropped and the `commands/` path case expects a pass; the CRLF case stays. |
   | The test file: scenario helpers and cases | They test local behaviour. | The `SCENARIOS` fixture, the `under`, `routed`, `load_error`, `holds` and `contains` helpers, and every case after "header and divider are not rows", the CRLF heading cases and the `uncovered_note` cases included. |
   | The test file: baseline helpers and cases | They test local behaviour. | The `BASELINE_COLUMNS`, `recorded`, `baselines_md`, `parsed`, `parse_error`, `Asked`, `reused`, `FakeGit` (which can compute its diff from the pathspecs it is given), `answer`, `unchanged` and `on_main` helpers, `BASE_A`, `BASE_B`, `APPENDED`, `_not_utf8_error`, `_real_baselines_shape`, `_star_crossing`, and every case from "a recorded baseline is the before" to the end of the `cases` list. The CRLF baselines cases and the `make_unchanged_since` and `make_on_this_branch` cases drive a `FakeGit` and never run git. |
4. `session-comparison.yml` differs from the source workflow in these ways:
   - The extension is `.yml`, not `.yaml`. Keep it: a required check keys on the workflow name, and a refresh that restores `.yaml` or the lowercase `name: session-comparison` can silently change which check a branch rule is waiting for.
   - The workflow `name:` is `Session comparison`, and the job has an added `name: comparison`.
   - The step names are reworded (`Comparison gate tests`, `Require the comparison for skill changes`) and the blank lines between steps are gone, like `validate-skills.yml`.
   - `python3` is `python`, and every `scripts/` path is `scripts/metrics/`.
   - The header comment says `skills/` where the source says `skills/ or commands/`, and `validate-skills` where it says `the lint jobs`.
   - The actions are pinned by commit SHA with a `# vN` comment because the source does; keep those pins aligned with the source.
5. Keep `COLUMNS`, `HEADER`, `DIVIDER` and `row()` byte-identical with diagrid-ai, so a row from either repo fits the same table.
6. Update the commit and date in `NOTICE`, and its local-change sentence, so the notice still describes what this copy changed. Then run `python scripts/metrics/test_session_metrics.py` and `python scripts/metrics/test_check_session_comparison.py`. `session-comparison.yml` runs the second one, and `validate-skills.yml` runs both.

Nothing in `scripts/metrics/` may be referenced from `skills/`, because installers copy skill folders to users.

### Scenarios

`evals/metrics/scenarios/` holds one JSON file per scenario: a fixed, named piece of work a skill is measured on, which is an existing eval case rerun by hand. Every key is required:

| Key | Meaning |
|---|---|
| `id` | Lowercase and hyphenated, and equal to the file's stem. |
| `skill` | The folder under `skills/` the scenario measures. |
| `eval` | The `id` of the case in `prompt_source` whose prompt the scenario runs. |
| `covers` | Glob patterns matched against the paths a pull request changes. A change that matches one needs before-and-after rows for this scenario. One of them must be under `skills/<skill>/`, the folder this scenario measures. |
| `prompt_source` | The eval suite that holds the case, such as `evals/create-workflow-java/evals.json`. |

No two scenarios may measure the same `skill`, and no two may list the same `skills/<skill>/...` pattern for a skill a scenario measures. Patterns under `skills/dapr-shared/` may repeat, because those templates serve several scenarios, and a change that matches several scenarios needs rows from only one of them. `node scripts/validate-skills.mjs` fails when a scenario names a skill folder or eval id that does not exist, when two scenarios measure one skill, and when a scenario's `covers` holds no pattern under its own `skills/<skill>/` — `skill` is read nowhere in the gate, so that pattern is the only thing making a change to the skill need the scenario's rows.

A changed path under `skills/` that no scenario covers needs no rows at all. The gate prints a note naming those paths, so an unmeasured skill folder is visible rather than quietly waved through; write a scenario for it when it is worth measuring. Rows from an unrelated scenario are not an alternative, and the gate does not accept them.

### Baselines

`evals/metrics/baselines.md` holds recorded session rows, one `## <scenario-id>` table per scenario: the ten columns `session_metrics.py` prints, then `client version`, `model`, `commit` and `date`. It is append-only, and the gate only reads it. A pull request may paste just its branch row under a scenario when a recorded row for that scenario was measured at a commit that is an ancestor of the merge base, with every path the scenario covers unchanged between that commit and the merge base. A missing file is fine; a malformed one fails the gate.

[`evals/metrics/README.md`](evals/metrics/README.md) is the procedure for taking a row: build a scratch workspace outside any checkout of this repo, copy the whole `skills/` folder to its `.claude/skills/`, run one arm alone, take the row from that folder, grade in a separate session. A run that measured a checkout of this repo, or whose row says `none (0)` under `skills`, or whose `plugin` cell names a version when a working tree was meant, is thrown away rather than corrected. The gate's failure message points at that file.

A pull request the gate applies to appends its own branch row to the scenario's table here, in the same pull request, so the next one has a fresh baseline. The gate does not count that row as a recorded baseline: it names a commit on the branch, which is not an ancestor of the merge base, so it still counts as this pull request's own measurement.

## Supported tools

These skills follow the [Agent Skills specification](https://agentskills.io/home) and are compatible with AI coding assistants that support it, including:

- [Claude Code](https://claude.com/product/claude-code)
- [OpenAI Codex](https://openai.com/index/introducing-codex/)
- [GitHub Copilot](https://github.com/features/copilot)
- [Google Gemini CLI](https://github.com/google-gemini/gemini-cli)
- [Cursor](https://www.cursor.com/)
- [Windsurf](https://windsurf.com/)
