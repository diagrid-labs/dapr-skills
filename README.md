# Dapr Workflow & Agent Skills

This repository contains skill definitions that can be used with Claude Code, GitHub Copilot CLI, and OpenAI Codex CLI to build Dapr Workflow applications and durable AI agent applications that run on Dapr Workflow.

### Workflow skills

- Text-spec skills: `create-workflow-dotnet`, `create-workflow-aspire`, `create-workflow-python`, `create-workflow-java` — describe the workflow in natural language and scaffold a runnable project.
- Building-blocks skill: `create-workflow-typescript` — scaffolds a TypeScript Dapr Workflow whose activities also exercise service invocation, pub/sub, bindings, jobs, state, and secrets, plus a small second service invoked over service invocation.
- Diagram-input skill: `create-workflow-from-diagram` — provide a workflow diagram (PNG / JPG / JPEG / GIF / WebP) or a BPMN 2.0 XML file; the skill extracts structure and generates code for Go, Python, .NET, Java, or JavaScript.
- Migration skill: `migrate-workflow-typescript` — analyzes an **existing** TypeScript/Node.js application (not a scaffold), proposes a Dapr building-block mapping for approval, and applies confirmed changes incrementally with verification between each.
- Add skills: `add-workflow-dotnet`, `add-workflow-java` — add Dapr Workflow to an **existing** project (ASP.NET Core, plain or Aspire, or a Spring Boot 4.0 Maven app for Java) after you approve a plan, with targeted edits and a build after each step.
- Review skills: `review-workflow-determinism`, `review-workflow-activity`, `review-workflow-management` — audit an existing .NET, Python or Java project.
- Operate skill: `operate-workflow` — troubleshoot stuck or failed runs on a running local or Kubernetes Dapr installation with the Dapr CLI (`dapr workflow`, `dapr scheduler`), and terminate, rerun, raise events or purge after you confirm.

### Agent skills

- Text-spec skills: `create-agent-python`, `create-agent-dotnet` — scaffold a durable agent app. Python covers the [`dapr-agents`](https://github.com/dapr/dapr-agents) SDK and the [`diagrid`](https://pypi.org/project/diagrid/) framework wrappers; .NET covers [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/) on Dapr Workflow via [`Diagrid.AI.Microsoft.AgentFramework`](https://www.nuget.org/packages/Diagrid.AI.Microsoft.AgentFramework).
- Review skills: `review-agent-tools`, `review-agent-memory`, `review-agent-orchestration`, `review-agent-observability` — audit tools, memory/state config, multi-agent pub/sub wiring, and tracing/metrics on an existing agent project.

### Pub/sub skills

- Create skills: `create-pubsub-dotnet`, `create-pubsub-python`, `create-pubsub-java` — scaffold a Dapr pub/sub publisher and subscriber app (`dapr run`, or Aspire for .NET; Python uses FastAPI; Java uses Spring Boot 4.0) from the event you describe. You choose the role and the subscription type (declarative by default, programmatic or streaming); the skills ask what the app publishes — the event, its topic, its fields and what the subscriber does with it — and never scaffold a built-in sample scenario.
- Add skills: `add-pubsub-dotnet`, `add-pubsub-python`, `add-pubsub-java` — add Dapr pub/sub to an **existing** project (ASP.NET Core, a FastAPI app for Python, or a Spring Boot 4.0 Maven app for Java) after you approve a plan, keeping the subscription type the project already uses.
- Review skills: `review-pubsub-publishing`, `review-pubsub-subscriptions`, `review-pubsub-components` — audit publishing code, subscriptions and handlers, and pub/sub components and wiring on an existing .NET, Python or Java project.

### Diagram skills

- Draw skill: `create-diagram` — describe a Dapr app, paste a Mermaid flowchart or attach an image (a sketch or an existing diagram to redraw) and the skill draws it as an SVG in the [docs.dapr.io](https://docs.dapr.io) style, using a small diagram engine it copies into your project's `diagrams/` folder. It can also export light and dark PNGs for slides. This is not the same as `create-workflow-from-diagram`, which turns an existing diagram into workflow code.

## Prerequisites

- One of: [Claude Code](https://claude.com/product/claude-code), [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/set-up/install-copilot-cli), or [OpenAI Codex CLI](https://developers.openai.com/codex/cli)
- [Docker](https://www.docker.com/products/docker-desktop/) or [Podman](https://podman.io/docs/installation)
- [Dapr CLI](https://docs.dapr.io/getting-started/install-dapr-cli/) (version 1.18+)
- Optional: [Diagrid Dapr Dev Dashboard](https://github.com/diagridio/dev-dashboard) to inspect workflow runs, sidecars, components and logs locally. The `create-*` skills check whether it is installed (`diagrid-dev-dashboard --version`) without ever stopping, and end with a tip to install or start it.

### For .NET skills

- [.NET 10 SDK](https://dotnet.microsoft.com/en-us/download)
- [C# LSP Plugin](https://claude.com/plugins/csharp-lsp)

### For Python skills

- Python 3.12+ for workflow skills, Python 3.11–3.13 for agent skills — [download Python](https://www.python.org/downloads/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

### For Java skills

- JDK 17+ — [download a JDK](https://adoptium.net/)
- [Maven 3.9+](https://maven.apache.org/download.cgi)
- Java skills use Spring Boot 4.0 (Dapr Java SDK 1.19). The Spring Boot integration is alpha in the SDK.

### For TypeScript skills

- [Node.js 22+ (LTS)](https://nodejs.org/en/download)

### For diagram skills

- Node.js 22+ (LTS) — [download Node.js](https://nodejs.org/en/download)
- Optional: Chromium for PNG export. The skill offers to install it: the `@playwright/test` package (about 13 MB) goes into the `diagrams/` folder, and the Chromium browser (about 150 MB) downloads once to the per-user Playwright cache, shared by every project. Without it you still get SVGs.

### For agent skills

- At least one LLM provider: an `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY` environment variable, or a local [Ollama](https://ollama.com/) instance on `http://localhost:11434`.

## Installation

The skills are distributed from [diagrid-labs/dapr-skills](https://github.com/diagrid-labs/dapr-skills). They are written for Claude Code and work best there; other agents ignore Claude-specific front-matter such as `allowed-tools` and `model`.

> **Install all skills together.** Skills read shared files from the `dapr-shared` support skill (`../dapr-shared/...`), and some review skills read the REFERENCE files of the matching create skills. Every install method below installs the full set by default.

### Claude Code

Add this repo as a plugin marketplace and install the `dapr-skills` plugin from within a Claude Code session:

```text
/plugin marketplace add diagrid-labs/dapr-skills
/plugin install dapr-skills@diagrid-labs
```

Alternatively, run `/plugin` and use the interactive UI to browse and install the plugin. To update or remove the plugin later, use `/plugin` and select the corresponding action.

### GitHub Copilot CLI

Copilot CLI reads the Claude plugin marketplace in this repo. From a terminal:

```shell
copilot plugin marketplace add diagrid-labs/dapr-skills
copilot plugin install dapr-skills@diagrid-labs
```

Start a new `copilot` session (or run `/skills reload` in an active one) and check that the skills are loaded with `/skills`. Update with `copilot plugin update dapr-skills` and remove with `copilot plugin uninstall dapr-skills`.

### OpenAI Codex CLI

Use the `skills` CLI (see [Any agent](#any-agent-npx-skills) below) with the Codex agent:

```shell
npx skills add diagrid-labs/dapr-skills --skill "*" -a codex
```

This installs to `.agents/skills/` (add `-g` for `~/.agents/skills/`), the folders Codex loads skills from. Restart Codex so it picks up the new skills. Copying the repository's `skills/` folder (including `dapr-shared`) into one of those folders by hand also works.

> GitHub Copilot CLI also reads `.agents/skills` and `~/.agents/skills`. If you use Copilot CLI together with Codex or `npx skills -a github-copilot`, install the skills only once to avoid loading duplicate skills in Copilot CLI.

### Any agent (`npx skills`)

The [`skills` CLI](https://github.com/vercel-labs/skills) installs the skills into Claude Code, Codex, GitHub Copilot, Cursor, and other agents. It requires Node.js.

```shell
# Install all skills; the CLI asks which agents to install to
npx skills add diagrid-labs/dapr-skills --skill "*"

# Non-interactive, user-wide, for specific agents
npx skills add diagrid-labs/dapr-skills --skill "*" -a claude-code -a codex -a github-copilot -g -y

# Update
npx skills update
```

To remove the skills, run `npx skills remove` and select the Dapr skills in the interactive list, or remove them by name (add `-g` if you installed them with `-g`):

```shell
npx skills remove add-pubsub-dotnet add-pubsub-java add-pubsub-python add-workflow-dotnet add-workflow-java check-prereq-agent-dotnet check-prereq-agent-python check-prereq-aspire check-prereq-dotnet check-prereq-java check-prereq-python create-agent-dotnet create-agent-python create-diagram create-pubsub-dotnet create-pubsub-java create-pubsub-python create-workflow-aspire create-workflow-dotnet create-workflow-from-diagram create-workflow-java create-workflow-python create-workflow-typescript dapr-shared migrate-workflow-typescript operate-workflow review-agent-memory review-agent-observability review-agent-orchestration review-agent-tools review-pubsub-components review-pubsub-publishing review-pubsub-subscriptions review-workflow-activity review-workflow-determinism review-workflow-management -y
```

Do not use `npx skills remove --skill "*"`: it removes **every** installed skill, including skills from other sources.

Project installs go to `.claude/skills/` (Claude Code) and `.agents/skills/` (Codex, Copilot, and others); add `-g` for a user-wide install. The `skills` CLI sends anonymous usage telemetry; set `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` to turn it off.

If you install only some skills (`--skill <name>`), also install their dependencies:

| Installing… | Also install |
| --- | --- |
| any skill | `dapr-shared` |
| `review-workflow-activity`, `review-workflow-determinism` | `create-workflow-python` |
| `review-workflow-management` | `create-workflow-python` |
| `review-agent-memory`, `review-agent-observability`, `review-agent-orchestration`, `review-agent-tools` | `create-agent-dotnet`, `create-agent-python` |
| `migrate-workflow-typescript` | `create-workflow-typescript` |

`node scripts/validate-skills.mjs` prints the current dependency list; update this table when it changes.

## Relationship to the diagrid plugin

Diagrid also publishes the [diagrid](https://github.com/diagridio/diagrid-ai) plugin (formerly `catalyst-ai@diagrid`). Both cover Dapr Workflows and durable agents, and they are designed to be installed together. The split is:

- **This plugin (`dapr-skills`)** — build and audit Dapr applications that run locally with the Dapr CLI (`dapr run`) or .NET Aspire. The review skills perform read-only audits of existing code and emit structured reports with stable rule ids.
- **`diagrid`** — build, deploy and operate applications on [Diagrid](https://www.diagrid.io/catalyst), including its MCP tools for the running system. Its determinism and idempotency skills guide you while you write workflow code that runs on Diagrid. For local Dapr apps, use this plugin's review skills.

Install `diagrid` with:

```text
claude plugin marketplace add diagridio/diagrid-ai
claude plugin install diagrid@diagrid
```

## How to use this

1. Start your agent (Claude Code, Copilot CLI, or Codex) in the directory where you want the generated project to be created, or in your existing project for `create-diagram` (the `diagrams/` folder is created there), `add-workflow-dotnet`, `add-workflow-java`, `add-pubsub-dotnet`, `add-pubsub-python`, `add-pubsub-java` and `migrate-workflow-typescript`.
2. Make sure the skills are installed (see [Installation](#installation)).
3. OPTIONAL: Run a `check-prereq-<language>` skill to verify your environment (e.g., "check prerequisites for .NET", "check prerequisites for Aspire", "check prerequisites for Python", "check prerequisites for Java", or "check prerequisites for Python agents"). Follow the instructions if the prerequisites are not met.
4. Run a `create-workflow-<language>`, `create-agent-<language>` or `create-pubsub-<language>` skill to scaffold the project (see the prompt examples below).
5. Depending on your access permissions, you may need to approve the usage of some tools during project generation.
6. Inspect the `README.md` file in the new folder after the project is created.

## Available skills

Invoke a skill by asking your agent in natural language — the example phrases below trigger each skill.

### Prerequisite checks

| Skill | Example prompt |
| --- | --- |
| `check-prereq-dotnet` | "check prerequisites for .NET" |
| `check-prereq-aspire` | "check prerequisites for Aspire" |
| `check-prereq-python` | "check prerequisites for Python" |
| `check-prereq-java` | "check prerequisites for Java" |
| `check-prereq-agent-python` | "check prerequisites for Python agents" |
| `check-prereq-agent-dotnet` | "check prerequisites for .NET agents" |

### Create a workflow

| Skill | Example prompt |
| --- | --- |
| `create-workflow-dotnet` | "create a workflow in .NET named ..." |
| `create-workflow-aspire` | "create a workflow with Aspire named ..." |
| `create-workflow-python` | "create a workflow in Python named ..." |
| `create-workflow-java` | "create a workflow in Java named ..." (Spring Boot 4.0) |
| `create-workflow-typescript` | "create a Dapr building blocks app in TypeScript named ..." |
| `create-workflow-from-diagram` | "create a Dapr workflow in `<language>` from this diagram" (attach a PNG/JPG/GIF/WebP image or a `.bpmn` file; supported output languages: Go, Python, .NET, Java, JavaScript) |

### Draw a diagram

| Skill | Example prompt |
| --- | --- |
| `create-diagram` | "draw a diagram of my Dapr app: a service with a sidecar, Redis state and Kafka pub/sub", "make an architecture diagram from this Mermaid flowchart" |

The skill asks once whether you want PNGs next to the SVG. To turn an existing diagram into workflow code, use `create-workflow-from-diagram` instead.

This diagram comes from the example scene [`skills/create-diagram/examples/orders-payments.mjs`](skills/create-diagram/examples/orders-payments.mjs): two apps with their sidecars, a Kafka pub/sub broker and a Redis state store. GitHub shows the light or dark PNG to match your theme.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="skills/create-diagram/examples/orders-payments-dark.png">
  <img alt="Orders and Payments apps with Dapr sidecars. The Orders sidecar publishes to Kafka pub/sub, which delivers to the Payments sidecar, and saves state to a Redis state store." src="skills/create-diagram/examples/orders-payments-light.png" width="632">
</picture>

### Migrate an existing application

| Skill | Example prompt |
| --- | --- |
| `migrate-workflow-typescript` | "migrate this app to Dapr", "add Dapr to my existing Node.js app" |

### Add a workflow to an existing project

| Skill | Example prompt |
| --- | --- |
| `add-workflow-dotnet` | "add a workflow to my .NET project", "add Dapr Workflow to this API" |
| `add-workflow-java` | "add a workflow to my Spring Boot app", "add Dapr Workflow to my Spring Boot project" (Spring Boot 4.0, Maven) |

### Create a pub/sub app

| Skill | Example prompt |
| --- | --- |
| `create-pubsub-dotnet` | "create a pub/sub app in .NET named ... that publishes a ... event on the ... topic" |
| `create-pubsub-python` | "create a pub/sub app in Python named ... that publishes a ... event on the ... topic" |
| `create-pubsub-java` | "create a pub/sub app in Java named ... that publishes a ... event on the ... topic" (Spring Boot 4.0) |

Describe the event, its fields and what the subscriber should do with it. Anything you leave out, the skill asks for — it never falls back to a sample domain. See [Example 13](#example-13-aspire-pubsub-app-with-a-declarative-subscription) and [Example 14](#example-14-python-streaming-subscriber).

### Add pub/sub to an existing project

| Skill | Example prompt |
| --- | --- |
| `add-pubsub-dotnet` | "add pub/sub to my .NET project: publish a ... event when ..." |
| `add-pubsub-python` | "add pub/sub to my FastAPI app: publish a ... event when ..." |
| `add-pubsub-java` | "add pub/sub to my Spring Boot app: publish a ... event when ..." (Spring Boot 4.0, Maven) |

All three reuse a domain type the project already has when one fits, and ask for the event and its fields when none does.

### Review pub/sub

| Skill | Example prompt |
| --- | --- |
| `review-pubsub-publishing` | "review my pub/sub publishing code" |
| `review-pubsub-subscriptions` | "review my Dapr subscribers" |
| `review-pubsub-components` | "review my pub/sub components" |

### Review an existing workflow

| Skill | Example prompt |
| --- | --- |
| `review-workflow-determinism` | "review workflow for determinism" |
| `review-workflow-activity` | "review workflow activities" |
| `review-workflow-management` | "review workflow management endpoints" |

### Operate running workflows

| Skill | Example prompt |
| --- | --- |
| `operate-workflow` | "why is workflow order-123 stuck in my cluster" |

### Create an agent

| Skill | Example prompt |
| --- | --- |
| `create-agent-python` | "create an agent in Python named ..." |
| `create-agent-dotnet` | "create an agent in .NET named ..." |

### Review an existing agent

| Skill | Example prompt |
| --- | --- |
| `review-agent-tools` | "review the agent tools in this repo" |
| `review-agent-memory` | "review this agent's memory and state store configuration" |
| `review-agent-orchestration` | "review this multi-agent project's orchestration" |
| `review-agent-observability` | "audit the observability of my dapr-agents project" |

## Prompt examples

### Example 1: .NET Aspire Onboarding process

Create a Dapr workflow app in .NET with Aspire named EmployeeOnboarding. The workflow automates the onboarding process of a new employee. The first activity is employee registration, which creates a new employeeId in a data store. Then 4 activities are called in parallel:

  1. AddEmployeeToInternalCommsTool
  2. AddEmployeeToBenefitsProgram
  3. UpdateOrgChart
  4. SendWelcomePackage

The input for the workflow contains the following fields:

- First name
- Last name
- Address
- Department

The input records for the 4 parallel activities include the employeeId. The workflow output should include the employeeId.

### Example 2: .NET StarTrek Enterprise Diagnostics

Create a .NET Workflow application named EnterpriseDiagnostics that performs a diagnostics scan for the spaceship Enterprise from Star Trek. The diagnostics start with parallel activities for analyzing the hull, analyzing the warp core, ship security protocols, and weapon systems. Once all these analyses are done, data is combined and a call is made that returns recommendations and priorities. The final activity should be a notification to the bridge with the results.

The input for the workflow contains the following fields:

- Ship name
- Date of diagnostics request
- Name of the engineer who requested the diagnostic

Use mock inputs and outputs for the activities.

### Example 3: Python Order Processing

Create a Dapr workflow app in Python named order_processing. The workflow processes an order. The first activity validates the order. Then 2 activities run in parallel:

  1. ReserveInventory
  2. ProcessPayment

Once both complete, a final activity sends an order confirmation.

The input for the workflow contains the following fields:

- Order ID
- Customer name
- Items (list)
- Total amount

### Example 4: Python StarTrek Enterprise Diagnostics

Create a Python Workflow application named enterprise_diagnostics that performs a diagnostics scan for the spaceship Enterprise from Star Trek. The diagnostics start with parallel activities for analyzing the hull, analyzing the warp core, ship security protocols, and weapon systems. Once all these analyses are done, data is combined and a call is made that returns recommendations and priorities. The final activity should be a notification to the bridge with the results.

The input for the workflow contains the following fields:

- Ship name
- Date of diagnostics request
- Name of the engineer who requested the diagnostic

### Example 5: Generate a Dapr workflow from a diagram

Drop a workflow diagram or BPMN file into the chat and ask Claude Code to scaffold a Dapr workflow app from it:

> Create a Dapr workflow in Python from this diagram. *(attach `skills/create-workflow-from-diagram/examples/user-order.png`)*

> Scaffold a Go Dapr workflow from this BPMN file. *(attach `skills/create-workflow-from-diagram/examples/order-process.bpmn`)*

The skill extracts the workflow structure into an intermediate representation, validates it, and writes a runnable project in the chosen language. See `skills/create-workflow-from-diagram/REFERENCE.md` for the IR format and per-language notes.

`skills/create-workflow-from-diagram/examples/pizza-order.png` is intentionally *not* a clean diagram: its 60-minute timer branch has no outgoing flow and "call pizza delivery service" has no incoming flow. Use it to see the ambiguity path. The skill flags the gap and asks you how the flows connect instead of guessing, and generates no code until that's resolved.

### Example 6: Python agent with the `dapr-agents` SDK

Create an agent in Python named weather_agent using the native dapr-agents SDK. The agent answers weather questions for a city and uses a get_weather tool that returns temperature and conditions. Route the LLM through a Dapr conversation component backed by OpenAI. Include observability.

### Example 7: Multi-agent orchestrator in Python

Create a multi-agent orchestrator in Python named event_planner. The coordinator and three specialists (venue_scout, catering_coordinator, decoration_planner) all use the native dapr-agents SDK. Each specialist runs as its own Dapr app and registers in the shared `agent-registry` state store; the coordinator finds them there and calls each one as a child workflow, then broadcasts the final plan on `agents.broadcast`.

### Example 8: .NET agent with Microsoft Agent Framework

Create an agent in .NET named SupportAgent using Microsoft Agent Framework on Dapr Workflow. The agent answers customer support questions and uses a LookupOrder tool that takes an order ID and returns the order status. Route the LLM through a Dapr conversation component backed by OpenAI.

### Example 9: Review an existing agent project

> Review the agent tools in this repo

> Check the memory and state store configuration of this agent project

> Audit the observability of my dapr-agents project

### Example 10: TypeScript Dapr building blocks tour

Create a Dapr building blocks app in TypeScript named OrderFlow. Use the default Order Processing reference scenario: an order is priced by a separate pricing-service over service invocation, saved to state, paid for using a secret, and its completion is announced via pub/sub, an output binding, and a scheduled follow-up job.

### Example 11: Migrate an existing Node.js service to Dapr

Migrate this app to Dapr. Start with a read-only assessment report — don't change anything until I approve the plan.

### Example 12: Add a workflow to an existing .NET API

Add a Dapr workflow to the OrdersApi project: when an order is placed it should reserve stock, charge the payment and send a confirmation email.

### Example 13: Aspire pub/sub app with a declarative subscription

Create an Aspire pub/sub app named OrderFlow. The publisher publishes an OrderPlaced event on the orders topic. The subscriber uses a declarative subscription, logs each order it receives, and routes orders with an amount over 1000 to a separate handler called `large`.

The OrderPlaced message contains the following fields:

- Order id (identifies the message)
- Customer id
- Amount
- Placed at

### Example 14: Python streaming subscriber

Create a Python streaming subscriber named shipping for ShipmentDispatched events on the shipments topic. The subscriber logs each shipment it receives.

The ShipmentDispatched message contains the following fields:

- Shipment id (identifies the message)
- Carrier
- Dispatched at

### Example 15: FastAPI subscriber with content-based routing

Create a Python pub/sub subscriber named risk-check for OrderPlaced events on the orders topic. It logs each order and sends orders with an amount over 1000 to a separate handler called `large`.

The OrderPlaced message contains the following fields:

- Order id (identifies the message)
- Customer id
- Amount

### Example 16: Review pub/sub

Review the pub/sub subscriptions and components in this repo.

## License

This repository is MIT-licensed (see `LICENSE`), except `scripts/metrics/`, which is copied from `diagridio/diagrid-ai` and is Apache-2.0 (see `scripts/metrics/NOTICE`).
