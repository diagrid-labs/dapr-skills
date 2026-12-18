# Management Endpoints Checklist — TypeScript

Apply each rule below to every file in `management_files` produced by `review-detect-target.md` (typically `src/index.ts`). The "scope" is the Express routes registered on the app handed to `DaprServer({ serverHttp: app })`, and the `DaprWorkflowClient` calls those handlers make.

Rule source: the reference baseline for the canonical management surface is the `src/index.ts` in [`../create-workflow-typescript/REFERENCE.md`](../create-workflow-typescript/REFERENCE.md) and the request shapes in [`typescript-local-http.md`](typescript-local-http.md).

## Required endpoint coverage

The application must expose at least:

| Endpoint | Purpose | Rule for missing |
| --- | --- | --- |
| `POST /start` | Schedule a new workflow instance | `DWF-MGT-001` |
| `GET  /status/:instanceId` | Read workflow state | `DWF-MGT-002` |
| `POST /terminate/:instanceId` | Terminate a running instance | `DWF-MGT-003` |
| `POST /pause/:instanceId` | Suspend a running instance | `DWF-MGT-004` |
| `POST /resume/:instanceId` | Resume a suspended instance | `DWF-MGT-005` |

If a workflow yields `ctx.waitForExternalEvent(...)`, additionally require:

| Endpoint | Purpose | Rule for missing |
| --- | --- | --- |
| `POST /raise-event/:instanceId/:eventName` | Raise an external event into a workflow | `DWF-MGT-006` |

A router mounted with `app.use("/workflows", router)` may add a path prefix; the client call decides coverage, not the exact path.

## Per-rule heuristics

| Rule id | Severity | What to detect | Why it matters | Suggested fix |
| --- | --- | --- | --- | --- |
| DWF-MGT-001 | critical | No `app.post(` handler that calls `scheduleNewWorkflow` | Without a start endpoint the workflow cannot be invoked over HTTP; the SDK exposes no management routes of its own. | Add a `POST /start` handler that calls `workflowClient.scheduleNewWorkflow(<workflow>, input, input.id)`. |
| DWF-MGT-002 | critical | No `app.get(` handler that calls `getWorkflowState` | Operators cannot inspect workflow state. | Add a `GET /status/:instanceId` handler. |
| DWF-MGT-003 | critical | No handler that calls `terminateWorkflow` | Stuck workflows cannot be cancelled without redeploying. | Add a `POST /terminate/:instanceId` handler that calls `terminateWorkflow(instanceId, null)`. |
| DWF-MGT-004 | warning | No handler that calls `suspendWorkflow` | No way to pause a workflow during incident response. | Add a `POST /pause/:instanceId` handler. |
| DWF-MGT-005 | warning | No handler that calls `resumeWorkflow` | Suspended workflows cannot be resumed. | Add a `POST /resume/:instanceId` handler. |
| DWF-MGT-006 | critical | A workflow yields `ctx.waitForExternalEvent(...)` but no handler calls `raiseEvent` | The instance waits until its timeout, or forever, because nothing can deliver the event. | Add a `POST /raise-event/:instanceId/:eventName` handler that passes `req.body` through as the payload. |
| DWF-MGT-007 | warning | The start handler passes a string literal or a module constant as the third argument of `scheduleNewWorkflow` | Concurrent calls clash on the same id, and a new start reuses the id of a completed run. | Use the request's own entity id (`input.id`), as the reference's start handler does, and return the id the call resolves to. |
| DWF-MGT-008 | warning | The start handler does not return the instance id that `scheduleNewWorkflow` resolves to | Callers cannot poll status. | Return `res.json({ instance_id: instanceId })`. |
| DWF-MGT-009 | warning | The status handler uses the result of `getWorkflowState` without a falsy check that answers 404 and returns | The call resolves to a falsy value for an unknown id, so the handler answers 200 with an empty body, or throws when it reads a field of it and Express turns that into a 500. | `if (!state) { res.status(404).json({ error: "instance not found" }); return; }` before reading the state. |
| DWF-MGT-010 | warning | Mutating handlers (start, terminate, pause, resume, raise-event, purge) with no authentication: no auth middleware in `app.use(...)`, no credential check in the handler | A public route can be abused to start or kill workflows. | Add auth middleware in front of the mutating routes, or document the upstream gateway that authenticates calls. |
| DWF-MGT-011 | critical | A handler that waits for the run before answering: a loop that re-reads `getWorkflowState` with no deadline, or a `workflowClient.waitForWorkflowStart(` / `waitForWorkflowCompletion(` call that passes neither `timeoutInSeconds` nor an `AbortSignal` | The request is held open for as long as the workflow runs, tying up a connection per call for a workflow designed to outlive the request. | Answer with the instance id and let the caller poll `/status`; if the handler has to wait, bound the wait — pass `timeoutInSeconds`, or an `AbortSignal` from an `AbortController` with a finite timeout — and answer 202 when it expires. |
| DWF-MGT-012 | warning | A purge handler that calls `purgeWorkflow` with no prior `getWorkflowState` check that the run is in a terminal state | Purging a running instance drops its in-flight history, and the boolean the call resolves to cannot tell "did not exist" from "was not purged". Purge is recursive and also removes child workflows. | Read the state first — falsy → 404, a `runtimeStatus` that is not one of `WorkflowRuntimeStatus.COMPLETED`, `.FAILED` or `.TERMINATED` → 409 (or terminate first) — then purge. |
| DWF-MGT-013 | warning | A handler that dereferences a nested member of `req.body`, or parses a path parameter (`parseInt`, `JSON.parse`), with no check, so malformed input throws inside the handler | Client errors get charged to the server, and an unhandled rejection in an Express handler leaves the request without a response at all. | Validate the body before calling the client and answer 400, and wrap the handler body in `try` / `catch`. |
| DWF-MGT-014 | info | The status response shape differs from the canonical `{ instanceId, name, runtimeStatus, createdAt, lastUpdatedAt, serializedOutput }` envelope, for example it returns the raw state object | Diverging shapes break shared dashboards and tooling, and returning the raw object exposes SDK internals. | Match the envelope used in the `src/index.ts` of `create-workflow-typescript/REFERENCE.md`. |
| DWF-MGT-018 | warning | A handler that reaches the runtime through `daprClient.workflow.` (`start`, `get`, `terminate`, …) instead of, or alongside, the `DaprWorkflowClient` instance | This SDK carries two workflow client APIs. `DaprClient.workflow` is management-only and usable only over HTTP: on the gRPC protocol every one of its methods throws `GRPCNotSupportedError` (`implementation/Client/GRPCClient/workflow.js`). It takes a workflow *name* rather than a `TWorkflow`, it has no `waitForWorkflowStart` or `waitForWorkflowCompletion`, and its `start`, `get` and `raise` are deprecated for removal in Dapr 1.20. Only `DaprWorkflowClient` pairs with the `WorkflowRuntime` the app registers its code with. | Make every management call on the `DaprWorkflowClient` instance and drop the `daprClient.workflow` calls. |

## Not applicable

- DWF-MGT-015 (OpenAPI metadata) — Express carries no route metadata of its own, and the skill prescribes no OpenAPI tooling for the TypeScript app, so there is nothing to detect and no fix to name that the reference supports.

## Confidence notes

- DWF-MGT-006 — Only fires if at least one file in `workflow_files` yields `ctx.waitForExternalEvent`; if the workflow files were not in scope, downgrade to "Please verify". Worth putting in the fix rather than a separate finding: `raiseEvent` does not await the underlying gRPC call, so a 200 from this route means the event was sent, not that the instance received it.
- DWF-MGT-009 — The `return` after the 404 is part of the rule: without it the handler carries on and answers twice.
- DWF-MGT-010 — Many local-dev apps intentionally omit auth; ask the user whether the deployment target is local-only. If it is, do not report the finding; otherwise, or when no answer is available, report it as a warning, which is its declared severity. Report it once, at the first mutating handler.
- DWF-MGT-011 — Both methods exist on `DaprWorkflowClient` and may be named in a finding, even though the reference's own list of client methods does not mention them. Verified by reading `workflow/client/DaprWorkflowClient.d.ts` from an installed copy of the pinned `@dapr/dapr` (version in [`dapr-versions.md`](dapr-versions.md)); that copy lives in an eval fixture's `node_modules`, which is gitignored, so the signature is quoted here rather than linked: `waitForWorkflowStart` and `waitForWorkflowCompletion` both take `(workflowInstanceId: string, fetchPayloads?: boolean, timeoutInSeconds?: number, signal?: AbortSignal): Promise<WorkflowState | undefined>`. Either bound satisfies the rule: a call passing `timeoutInSeconds` and no `AbortSignal` is properly bounded and is not a finding. Every parameter after the id is optional, so `waitForWorkflowCompletion(instanceId)` on its own is the unbounded form. The polling-loop form is unaffected.
- DWF-MGT-012 — The purge route in the reference checks only the boolean the call resolves to, which answers "not found" but still purges a running instance; that is this rule. A state check before the purge satisfies it.
- DWF-MGT-013 — `const input = req.body as OrderInput` passed straight to `scheduleNewWorkflow` is not this rule: the cast is erased at compile time and nothing in the handler throws. Only flag a dereference or a parse that can throw.
- DWF-MGT-014 — Report once, at the status handler's route line.
- DWF-MGT-018 — Cite the `daprClient.workflow.` line. An app that imports `DaprClient` for state, pub/sub or bindings is not this rule; only the `workflow` property of it is.

## Cross-reference

Workflow bodies and activity bodies are out of scope here: `review-workflow-determinism` and `review-workflow-activity` cover them. DWF-MGT-006 is the one rule that reads a workflow file, and only to see whether it waits for an external event.
