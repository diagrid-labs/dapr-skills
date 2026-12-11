# Operate and Troubleshoot Dapr Workflows — Reference

Commands and flags are from Dapr CLI 1.19.1. Runtime behaviour is from Dapr 1.19; the outputs, the reminder names, the `-x` encoding and the no-worker behaviour were checked on 2026-12-11 against a 1.19.3 self-hosted runtime and a 1.19.3 Helm install on Kubernetes (three Scheduler replicas, a two-replica app). Every `dapr workflow` and `dapr scheduler` command below takes `-k -n <namespace>` on Kubernetes; they are left out of the examples to keep them short.

## Contents

- [How the CLI reaches workflow state](#how-the-cli-reaches-workflow-state)
- [`dapr workflow` commands](#dapr-workflow-commands)
- [`dapr scheduler` commands](#dapr-scheduler-commands)
- [Consequences](#consequences)
- [Diagnose: the four questions](#diagnose-the-four-questions)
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
| `dapr scheduler export -o <file>` | Writes every job and reminder in the cluster, with its counter, to a binary file. It is not limited by `-n`: on Kubernetes it captured another namespace's jobs with `-n` left at `default`. | No |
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

## Diagnose: the four questions

Each answer below was seen on Dapr 1.19.3 unless it says otherwise.

### 1. Where did it stop?

`dapr workflow history <instance-id> -a <app-id> -o wide`, read from the bottom up:

| Last events | Meaning |
|---|---|
| `TaskScheduled` with no `TaskCompleted` / `TaskFailed` | An activity is outstanding. Go to question 3: is a worker there to run it? |
| `TimerCreated` with no `TimerFired`, `origin=createTimer` | A durable timer, due at `fireAt`. Before `fireAt` this is normal; after it, go to question 2. |
| `TimerCreated` with no `TimerFired`, `origin=externalEvent(<event-name>)` | Waiting for an external event with that exact name. `fireAt=9999-12-31T23:59:59Z` means no timeout: it waits until the event arrives. If the sender says it sent it, compare instance ID, app ID and event name with this line. |
| `ChildWorkflowCreated` with no `ChildWorkflowCompleted` / `ChildWorkflowFailed` | Waiting on a child workflow. Ask the four questions about the child's instance ID. |
| `ExecutionSuspended` | Suspended; the details hold the reason. |
| `ExecutionStalled` | Stopped on purpose by the 1.19 versioning checks after a deploy; the details give the reason. (From the runtime source, not seen in the lab.) |
| `TaskFailed`, then `ExecutionCompleted` with status `FAILED` | Failed. Go to question 4. |

`EVENTID` is the column `rerun -e` takes. To retry a failed activity, pass the `EVENTID` of its `TaskScheduled`: the new instance keeps the history before that event and runs that activity again.

### 2. What would wake it next?

`dapr scheduler list --filter workflow -o wide` (and `--filter activity`). Each row has `BEGIN` (when it is due), `COUNT` (how many times it has fired) and `LAST TRIGGER`.

Reminder names on a `workflow/<app-id>/<instance-id>/...` row:

- `timer-<id>`: a durable timer or an external-event wait; `<id>` is the `EVENTID` of its `TimerCreated`.
- `new-event-...`: wakes the instance to process a new event. The suffix says which: `-tc-<id>` activity completed, `-tf-<id>` activity failed, `-cwc-<id>` / `-cwf-<id>` child completed or failed, `-er-` raised event, `-tmf-` timer fired. (Names from the 1.19 source; older runtimes differ.)
- `start...`: starts the instance.

| Reading | Meaning |
|---|---|
| Row due in the future | Nothing is wrong yet; it fires at `BEGIN`. |
| Row due in year 9999 | An external-event wait with no timeout. Not junk: leave it. |
| `BEGIN` in the past, `COUNT` 0 | Due but not delivered: the Scheduler holds it until a sidecar with the app's workflow worker connected can take it. Go to question 3. When the worker connected in the lab, the timer fired at once and the instance completed. |
| `COUNT` above 0 on a row that is still there | Delivered at least once without the instance moving on. Read the sidecar logs for the instance ID. (From the field's meaning; not seen in the lab.) |
| No row for a `RUNNING` instance | Normal while an activity is running in a worker now. On 1.19 with the `WorkflowsFastPath` preview feature, activities can run without an `activity/...` row. |
| "No jobs found in namespace \"default\"" | `-n` was left out. Repeat with the app's namespace before concluding nothing is pending. |

### 3. Can anything process it?

| Reading | Meaning |
|---|---|
| `dapr workflow ... -k` fails with `dapr app with id '<app-id>' not found in namespace <namespace>` | No running pod has that app ID: scaled to zero, crash-looping, or the wrong namespace or app ID. `dapr scheduler` still works. |
| A state-changing command fails with `no workflow worker is connected for app '<app-id>'` | The sidecar is up but the app process is down or has not registered its workflow worker. `list` and `history` still work. Retry once the app is up. |
| Scheduler log `Sidecar connected: <namespace>/<app-id> (actorTypes=[... .activity ... .workflow])` | The worker is connected and the Scheduler can deliver to it. |
| No such line for the app, or no `.workflow` type in it | The Scheduler has nowhere to deliver this app's reminders. |
| Worker connected, but rows stay due with `COUNT` 0 | The sidecar's Scheduler connection. On runtimes older than 1.16.13 a lost Scheduler stream never reconnected; restarting the sidecar recovers it, and upgrading fixes it. (From a production case, not seen in the lab.) |

### 4. Why did the step fail?

| Reading | Meaning |
|---|---|
| `TaskFailed` with `errorType` and `errorMsg` in `-o wide` | The activity threw. `list -s FAILED -o wide` shows the same message in `FAILURE MESSAGE`: group instances by it and read one history per group. |
| The same failure after a rerun | `rerun` replays the activity with the same input, so it fails the same way until the cause is fixed. In the lab a rerun with no fix failed again. Confirm the cause is gone, or that it was transient, before proposing a rerun. |
| A failure that started after a deploy | Ask what changed and when, and compare with the instance's start time. A workflow body that changed under in-flight instances fails where the old history and the new code diverge. Run `review-workflow-determinism` on that code. |
| The fix needs a different input | `-x` sends text as a JSON string. An activity that expects a number or object cannot be corrected from the CLI; use the app's own endpoint or an SDK client. |

## Logs and metrics

Sidecar logs carry the instance ID, so filter on it:

```shell
# Kubernetes
kubectl logs <pod> -c daprd -n <namespace> --since=1h | grep <instance-id>
# Scheduler (Kubernetes): which sidecars connected, and with which actor types
kubectl logs -n dapr-system -l app=dapr-scheduler-server --since=1h --prefix | grep 'Sidecar connected: <namespace>/<app-id>'
```

On a local `dapr run`, the sidecar log is interleaved with the app output. Search that output for the instance ID.

Prometheus metrics from the sidecar (port 9090 by default):

- `dapr_runtime_workflow_execution_count`: workflow executions by `status` (`success`, `failed`, `recoverable`, `terminated`).
- `dapr_runtime_workflow_activity_execution_count` and `dapr_runtime_workflow_activity_execution_latency`: per activity name.
- `dapr_runtime_workflow_operation_count` and `dapr_runtime_workflow_operation_latency`: API calls (start, terminate, raise event, ...).

An alert that catches failing activities:

```text
sum by (activity_name, namespace, app_id) (rate(dapr_runtime_workflow_activity_execution_count{status="failed"}[10m])) > 0
```
