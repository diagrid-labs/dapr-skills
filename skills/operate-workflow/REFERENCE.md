# Operate and Troubleshoot Dapr Workflows — Reference

Commands and flags are from Dapr CLI 1.19.1. Runtime behaviour is from Dapr 1.19; the outputs, the reminder names, the `-x` encoding and the no-worker behaviour were checked on 2026-12-11 against a 1.19.3 self-hosted runtime and a 1.19.3 Helm install on Kubernetes (three Scheduler replicas, a two-replica app). Every `dapr workflow` and `dapr scheduler` command below takes `-k -n <namespace>` on Kubernetes; they are left out of the examples to keep them short.

## Contents

- [How the CLI reaches workflow state](#how-the-cli-reaches-workflow-state)
- [`dapr workflow` commands](#dapr-workflow-commands)
- [`dapr scheduler` commands](#dapr-scheduler-commands)
- [Consequences](#consequences)
- [Reading a history](#reading-a-history)
- [Reading the Scheduler rows](#reading-the-scheduler-rows)
- [Symptoms](#symptoms)
- [Logs and metrics](#logs-and-metrics)

## How the CLI reaches workflow state

- `dapr workflow` talks gRPC to a running sidecar of the app ID you pass with `-a`. Locally it finds the sidecar with `dapr list`. On Kubernetes it port-forwards to the first pod of that app ID in the namespace. It honours `DAPR_API_TOKEN` when the sidecar requires one.
- If `-a` is left out and exactly one Dapr app is running (in that namespace), it uses that one. With more than one it fails and asks for `--app-id`.
- `dapr workflow list` uses the sidecar's instance-listing API on runtime 1.17 and newer. On 1.16 it falls back to reading the actor state store directly and then needs `--connection-string` (and `--table-name` if the table or collection is not the default).
- `dapr scheduler` reads the Scheduler's embedded etcd directly. On Kubernetes it port-forwards to the Scheduler in `--scheduler-namespace` (default `dapr-system`). It does not need the app to be running.
- Neither command takes a kube context flag. They use the current `kubectl` context.

## `dapr workflow` commands

| Command | What it does | Changes state |
|---|---|---|
| `dapr workflow list -a <app-id> [-o short\|wide\|json\|yaml]` | Lists instances. Filters: `-s <STATUS>`, `-w <WorkflowName>`, `-m <age>`. `-m` keeps instances **created within** that window (`2h45m`) or since that time (`2023-01-02T15:04:05`). `-o wide` adds created and last-update times, custom status and the failure message. | No |
| `dapr workflow history <instance-id> -a <app-id> [-o short\|wide\|json\|yaml]` | Prints the instance's event history. `wide` adds event IDs, timestamps, the execution ID and the router (cross-app). | No |
| `dapr workflow suspend <instance-id> -a <app-id> [-r <reason>]` | Pauses a running instance. Activities already dispatched still finish. | Yes |
| `dapr workflow resume <instance-id> -a <app-id> [-r <reason>]` | Resumes a suspended instance. | Yes |
| `dapr workflow terminate <instance-id> -a <app-id> [-o <json>]` | Ends a running instance as `TERMINATED`. | Yes |
| `dapr workflow raise-event <instance-id>/<event-name> -a <app-id> [-x <json>]` | Delivers an external event. The argument is one string, instance ID and event name joined by `/`. | Yes |
| `dapr workflow rerun <instance-id> -a <app-id> [-e <event-id>] [--new-instance-id <id>] [-x <json>]` | Starts a **new** instance that replays the old history up to `<event-id>` and continues from there. Without `-e` it starts from the beginning. | Yes |
| `dapr workflow run <WorkflowName> -a <app-id> [-i <instance-id>] [-x <json>] [-s <start-time>]` | Starts a new instance. `-s` takes RFC 3339 or a duration. | Yes |
| `dapr workflow purge <instance-id>... -a <app-id>` | Deletes terminal instances and their Scheduler jobs. A running instance is refused with `orchestration has not yet completed`. | Yes |
| `dapr workflow purge -a <app-id> --all-older-than <age> [--all-filter-status <STATUS>]` | Bulk purge of terminal instances **created before** that age or time. `--all` purges every terminal instance. | Yes |
| `dapr workflow purge ... --force` | Purges regardless of state, outside the workflow state machine. Can corrupt state; only when nothing is processing the instance. | Yes |

`-x` takes the text you type and delivers it as a JSON **string**: `-x 50` arrives as `"50"`, and `-x '"yes"'` arrives as `"\"yes\""`, quotes included. The CLI cannot send a JSON number or object. If the workflow or activity expects a string, pass the bare text (`-x yes`); if it expects a number or an object, use the app's own management endpoint or an SDK client instead. On `rerun`, `-x` replaces the input of the activity at `-e`.

A purge takes either instance IDs or the bulk flags, not both.

Rerun is refused when the source instance is not in a terminal state, failed history-signature verification, or is a child workflow. Rerun the parent instead.

## `dapr scheduler` commands

| Command | What it does | Changes state |
|---|---|---|
| `dapr scheduler list [--filter all\|app\|actor\|workflow\|activity] [-o short\|wide\|json\|yaml]` | Lists jobs and reminders for the namespace given with `-n`. | No |
| `dapr scheduler get <name>...` | One or more entries by name (see the formats below). | No |
| `dapr scheduler export -o <file>` | Writes every job and reminder, with its counter, to a binary file. | No |
| `dapr scheduler import -f <file>` | Loads a file written by `export`. | Yes |
| `dapr scheduler delete <name>...` | Deletes entries by name. | Yes |
| `dapr scheduler delete-all <key>` | Deletes every entry matching a key: `all`, `app[/<app-id>]`, `actor[/<type>[/<id>]]`, `workflow[/<app-id>[/<instance-id>]]`. | Yes |

Entry names:

- `workflow/<app-id>/<instance-id>/<reminder-name>`: a reminder that wakes a workflow instance.
- `activity/<app-id>/<activity-id>`: a reminder that runs an activity.
- `app/<app-id>/<job-name>` and `actor/<type>/<id>/<reminder-name>`: Jobs API jobs and ordinary actor reminders.

## Consequences

Tell the user the consequence with the command, before they confirm.

| Command | Consequence |
|---|---|
| `suspend` / `resume` | Reversible. History is kept. |
| `raise-event` | Not idempotent: raising it twice delivers two events, and a workflow that waits twice consumes both. |
| `rerun` | Starts a **new** instance from the old history up to `-e`; the original is untouched and keeps its ID. The re-executed steps run for real, so their side effects happen again. |
| `run` | Starts a new instance. With an `-i` that belongs to a completed instance, that instance restarts unless the runtime enforces unique instance IDs. |
| `terminate` | Cannot be resumed. History is kept, and the instance can still be rerun. |
| `purge` | Irreversible, and it deletes the history you are diagnosing from. Save `dapr workflow history <instance-id> -o json` first if the record may be needed. |
| `purge --force` | Irreversible and outside the state machine; can leave state corrupt. Only when nothing is processing the instance. |
| `scheduler delete` / `delete-all` | Irreversible. A deleted reminder is never re-created, so a running instance that needed it stays stuck. Export first. |
| `scheduler import` | Writes every job in the file back, including any that were deleted or have fired since the export. |

## Reading a history

Read from the bottom up. The last few events say what the instance is waiting for:

| Last events | Meaning |
|---|---|
| `TaskScheduled` with no matching `TaskCompleted` / `TaskFailed` | An activity is outstanding. |
| `TimerCreated` with no `TimerFired` | Waiting. The details say on what: `origin=createTimer` is a durable timer due at `fireAt`; `origin=externalEvent(<event-name>)` is `WaitForExternalEvent` for that event name, and `fireAt=9999-12-31T23:59:59Z` means it has no timeout. |
| `ChildWorkflowCreated` with no `ChildWorkflowCompleted` / `ChildWorkflowFailed` | Waiting on a child workflow. Run `history` on the child's instance ID. |
| `ExecutionStalled` | The instance stopped on purpose, usually a 1.19 workflow version mismatch after a deploy. The details give the reason. |
| `EventRaised` | An external event arrived. |
| `ExecutionSuspended` | Suspended; the details hold the reason. |
| `ExecutionCompleted` | Finished. On failure, `-o wide` shows `failureType` and `failureMessage`; the `TaskFailed` before it shows the activity's `errorType` and `errorMsg`. |

`-o wide` adds the `EVENTID` column. Pass that value to `rerun -e` to replay up to just before a failed step.

## Reading the Scheduler rows

With `-o wide`, each row has `BEGIN` (when it is next due), `COUNT` (how many times it has fired), `LAST TRIGGER`, and the schedule, repeats and TTL.

Reminder names on a `workflow/...` row:

- `start...`: starts the instance.
- `new-event-...`: wakes the instance to process a new event. The suffix says which: `-tc-<id>` activity completed, `-tf-<id>` activity failed, `-cwc-<id>` / `-cwf-<id>` child workflow completed or failed, `-er-` raised event, `-tmf-` timer fired. `<id>` is the `EVENTID` of the matching `TaskScheduled` or `ChildWorkflowCreated` in the history. (These suffixes are from 1.19; older runtimes name the reminders differently.)
- `timer-<id>`: a durable timer (`CreateTimer`, or the timeout of `WaitForExternalEvent`); `<id>` is the `EVENTID` of its `TimerCreated`.

How to read them:

- **`BEGIN` in the past, `COUNT` 0**: due but not delivered. The Scheduler holds a workflow reminder until a sidecar with that app's workflow worker connected can take it. The usual cause is that the app process is down or has not registered its worker; the row stays and fires as soon as the worker connects, and the instance carries on. If the app is up and connected, check the sidecar's Scheduler connection and the Scheduler pods.
- **`COUNT` above 0 on a row that is still there**: it has been delivered at least once without the instance moving on. Read the sidecar logs for the instance ID.
- **No row for a `RUNNING` instance**: normal while it waits on an event with no timeout, or on an activity that is running in a worker now. On 1.19 with the `WorkflowsFastPath` preview feature, activities can run without a `run-activity` reminder, so a missing activity row is not a fault by itself.
- **Rows for an instance that is already `COMPLETED` or purged**: leftovers. They are harmless if they no longer fire. Remove them only with an explicit `dapr scheduler delete`.

## Symptoms

| Symptom | Check | Likely cause | Fix |
|---|---|---|---|
| `dapr workflow list` returns nothing | `dapr list` / `dapr list -k --namespace <ns>`; the components loaded by the sidecar | Wrong app ID or namespace; the state store lacks `actorStateStore: "true"`; runtime 1.16 without `--connection-string` | Use the app ID that registered the workflow; fix the component (see `../dapr-shared/dapr-statestore.md`) |
| Instance stays `PENDING` | `start-...` row in `dapr scheduler list --filter workflow -o wide`; sidecar logs | No worker has registered the workflow name (app not running, or name mismatch); sidecar not connected to the Scheduler | Start the app or fix the registered name; restart the sidecar if it lost the Scheduler connection |
| `RUNNING`, last event `TaskScheduled`, nothing for a long time | `activity/...` row; the app's own logs for the activity name | Activity still running; activity not registered under that name in the app; app crashed mid-activity and has not restarted | Wait, or fix registration and restart. If it must stop: `terminate`, then `rerun` once fixed |
| `RUNNING`, last event `TimerCreated`, past its fire time | `timer-...` row: `BEGIN`, `COUNT` | App's workflow worker not connected (row due, `COUNT` 0, app down); or the sidecar lost its Scheduler connection | Start the app; the overdue timer then fires at once. If the app is up, check the Scheduler pods and the sidecar's Scheduler connection; on runtimes older than 1.16.13 a lost Scheduler stream never reconnected, so restart the sidecar and upgrade |
| `RUNNING`, waiting for an event that the sender says it sent | History has no `EventRaised`; the `TimerCreated` details name the event it waits on (`origin=externalEvent(<event-name>)`); the sender's logs | Event sent to a different instance ID, app ID or event name | `raise-event <instance-id>/<event-name>` with the name from the history |
| Every `dapr workflow -k` command fails with `dapr app with id '<app-id>' not found in namespace <namespace>` | `kubectl get pods -n <namespace>`; `dapr list -k -A`; `dapr scheduler list` still works | No running pod has that app ID: scaled to zero, crash-looping, wrong namespace or wrong app ID | Fix the deployment. Due timers wait in the Scheduler (`COUNT` 0) and fire as soon as a pod connects |
| `terminate`, `raise-event`, `purge` and similar fail with `no workflow worker is connected for app '<app-id>'` | `dapr list`; the app's process or pod; `list` and `history` still work | The app process is down or has not registered its workflow worker with the sidecar; the sidecar alone cannot run workflow operations | Start the app (or wait for it to connect) and retry |
| `FAILED` | `list -s FAILED -o wide` (the `FAILURE MESSAGE` column groups them); then `history` on one instance per message | Activity threw and retries ran out; non-determinism error after a code change; a 1.19 version mismatch after a deploy | Fix the cause, then `rerun <id> -e <event-id>` from before the failed step. For non-determinism, run `review-workflow-determinism` |
| `SUSPENDED` unexpectedly | `history` for the suspend event and its reason | Someone or something called suspend | `resume` once the reason is understood |
| State store keeps growing | `dapr workflow list -s COMPLETED -o json`, counting entries whose `created` is before the cutoff (`-m` cannot do this: it keeps the newer ones) | Terminal instances are never purged | `purge --all-older-than <age>` after confirming the count; add a retention or purge job |
| Everything is slow | Metrics below; Placement and Scheduler pod health | Sidecar CPU limits, state store latency, too many instances on one replica | Scale the app; check the state store; look at the activity latency metric before changing code |

## Logs and metrics

Sidecar logs carry the instance ID, so filter on it:

```shell
# Kubernetes
kubectl logs <pod> -c daprd -n <namespace> --since=1h | grep <instance-id>
# Scheduler (Kubernetes): which sidecars connected, and with which actor types
kubectl logs -n dapr-system -l app=dapr-scheduler-server --since=1h --prefix | grep 'Sidecar connected: <namespace>/<app-id>'
```

A healthy workflow app's Scheduler connection lists `dapr.internal.<namespace>.<app-id>.workflow` and `.activity` in its `actorTypes`. If the app's line is missing or has no workflow types, the Scheduler has nowhere to deliver that app's timers and reminders.

On a local `dapr run`, the sidecar log is interleaved with the app output. Search that output for the instance ID.

Prometheus metrics from the sidecar (port 9090 by default):

- `dapr_runtime_workflow_execution_count`: workflow executions by `status` (`success`, `failed`, `recoverable`, `terminated`).
- `dapr_runtime_workflow_activity_execution_count` and `dapr_runtime_workflow_activity_execution_latency`: per activity name.
- `dapr_runtime_workflow_operation_count` and `dapr_runtime_workflow_operation_latency`: API calls (start, terminate, raise event, ...).

An alert that catches failing activities:

```text
sum by (activity_name, namespace, app_id) (rate(dapr_runtime_workflow_activity_execution_count{status="failed"}[10m])) > 0
```
