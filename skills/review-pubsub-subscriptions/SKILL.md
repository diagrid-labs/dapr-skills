---
name: review-pubsub-subscriptions
description: Reviews Dapr pub/sub subscriptions and handlers in .NET, Python, Java and TypeScript for CloudEvent handling, response statuses, idempotency, dead-letter handling and duplicates. Use for "review my Dapr subscribers" or "check pub/sub handlers for idempotency".
allowed-tools:
  - Read
  - Grep
  - Glob
---

# Review Dapr Pub/sub — Subscriptions and Handlers

## Overview

Reviews how an app receives Dapr pub/sub messages: declarative `kind: Subscription` files, programmatic subscriptions (`[Topic]`, `.WithTopic`, `DaprApp.subscribe`, Java `@Topic`) and streaming subscriptions (`Dapr.Messaging`, `subscribe_with_handler`, Java `subscribeToTopic`). Checks CloudEvent handling, `SUCCESS` / `RETRY` / `DROP` responses, idempotency, dead-letter handling, `match` expressions, the same topic subscribed through two types, and declarative routes that have no endpoint. Read-only: this skill never modifies source files. Publishing code and component configuration are out of scope and are covered by `review-pubsub-publishing` and `review-pubsub-components`.

## Execution Order

You MUST follow these phases in strict order. Do not load files outside the agreed scope, and do not write or edit any files.

1. **Resolve scope** — Read [`../dapr-shared/review-scope-prompt.md`](../dapr-shared/review-scope-prompt.md) and follow it to set `scope_root`.
2. **Detect target** — Read [`../dapr-shared/review-detect-target-pubsub.md`](../dapr-shared/review-detect-target-pubsub.md) and follow it to produce `language`, `subscriptions`, `handler_files`, `subscription_files`, plus `publisher_files` and `run_files` as context. If `subscriptions` is empty, emit the "Nothing to review" report defined in `review-report-format.md` with the reason `no pub/sub subscription files found in <scope_root>` (no rule id, not counted in `Found:`) and stop.
3. **Load checklist** — Based on `language`, read exactly one of:
   - `dotnet` or `aspire` → [`../dapr-shared/review-pubsub-subscriptions-dotnet.md`](../dapr-shared/review-pubsub-subscriptions-dotnet.md)
   - `python` → [`../dapr-shared/review-pubsub-subscriptions-python.md`](../dapr-shared/review-pubsub-subscriptions-python.md)
   - `java` → [`../dapr-shared/review-pubsub-subscriptions-java.md`](../dapr-shared/review-pubsub-subscriptions-java.md)
   - `typescript` → [`../dapr-shared/review-pubsub-subscriptions-typescript.md`](../dapr-shared/review-pubsub-subscriptions-typescript.md)
4. **Apply rules per type** — Group `subscriptions` by `type` (`declarative`, `programmatic`, `streaming`). For each group, apply only the rules whose **Types** column includes that type (HTTP means declarative or programmatic) to the entries and their handlers. The TypeScript checklist has no **Types** column: it covers the programmatic `server.pubsub.subscribe` form only, and tells you what to do with any other entry. Then run the **cross-type pass** over all subscriptions together; the TypeScript checklist marks both of its rules not applicable, so `typescript` skips this pass:
   - `DPS-SUB-014` — the same pubsub and topic subscribed through two or more types in one app. Resolve `scopes` to app ids first.
   - `DPS-SUB-015` — a declarative `routes.default` or `rules[].path` with no matching POST endpoint in the app it is scoped to.
5. **Report** — Format every finding using the canonical template from [`../dapr-shared/review-report-format.md`](../dapr-shared/review-report-format.md). Group by severity, then rule id, then file path. Put low-confidence findings (indirect side effects, handler files outside the scope) under `## Please verify`.
6. **Show final message** — Your last output is the report. Do not append a summary or next-action prompt other than the `## Next steps` block defined by the report format. Clarifying questions are always allowed during the review (see the report format); once answered, the report is still your last output.

## Prerequisites

- Read access to the project directory.
- No build, compile, or run step is required — this skill is fully static.

## Allowed tools

`Read`, `Grep`, `Glob` only. The skill MUST NOT call `Bash`, `Write`, or `Edit`.

## Rules

The full rule list, including detection patterns, severities, applicable subscription types and suggested fixes, lives in the loaded language checklist:

- [.NET / Aspire rules](../dapr-shared/review-pubsub-subscriptions-dotnet.md) — `DPS-SUB-001` … `DPS-SUB-016`
- [Python rules](../dapr-shared/review-pubsub-subscriptions-python.md) — `DPS-SUB-001` … `DPS-SUB-016`
- [Java rules](../dapr-shared/review-pubsub-subscriptions-java.md) — `DPS-SUB-001` … `DPS-SUB-020` (`001`, `003` and `011` reserved, `013` for the listener form only)
- [TypeScript rules](../dapr-shared/review-pubsub-subscriptions-typescript.md) — `DPS-SUB-005`, `-006`, `-007`, `-013` and `-021` only; `server.pubsub.subscribe` is the one verified form, so the declarative and streaming rules do not apply

A rule id that applies to only one language is reserved on the other side (`DPS-SUB-001` and `DPS-SUB-003` are .NET-only; `DPS-SUB-011` is Python-only; `DPS-SUB-013` applies to Python, TypeScript and the Java listener form; `DPS-SUB-016` applies to Python and Java; `DPS-SUB-017` … `DPS-SUB-020` are Java-only; `DPS-SUB-021` is TypeScript-only, because `server.pubsub.subscribe(...)` has to be called before `server.start()`). Rule ids are stable across releases. New rules append; deprecated rule ids are reserved. Never reuse `DWF-*` or `DAG-*` ids.

Follow the checklist's streaming notes and confidence notes: never describe `DROP` as silently discarded, never report a missing `appPort` for a streaming-only app, do not suggest `Drop` for malformed JSON on a .NET streaming handler, and never suggest returning `RETRY` or `DROP` from a Java Flux consumer (`subscribeToTopic`; the SDK acks every event it emits). The deprecated Java listener form returns its own status. In TypeScript a handler that throws is caught by the SDK and reported as `RETRY`, so a rethrow is a sound fix there; what acknowledges a message silently is a path that returns no status at all, which defaults to `SUCCESS`.

If the scope has apps in more than one language, produce one report per language.

## Show final message

The last thing you emit MUST be the report from step 5, including the `## Next steps` section. The `## Next steps` block should suggest:

- Run `review-pubsub-components` next if it has not yet been run on this scope.
- Run `review-pubsub-publishing` next if any publisher files exist.
- Re-run this skill after fixes if any critical findings were reported.

Do not add any text after the report.
