---
name: operate-workflow
description: Troubleshoots and operates Dapr Workflow runs on local or Kubernetes Dapr with the Dapr CLI, and changes nothing until you confirm. Use for "why is my workflow stuck" or "find failed workflows". For Diagrid use the diagrid plugin.
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash(dapr --version)
  - Bash(dapr list)
  - Bash(kubectl config current-context)
---

# Operate and Troubleshoot Dapr Workflows

## Overview

Finds out why a Dapr Workflow instance is stuck, failed or slow on a running Dapr installation, local (`dapr run`) or Kubernetes, and carries out the fix the user approves. It works through the Dapr CLI (`dapr workflow`, `dapr scheduler`), `kubectl` and the sidecar logs. It never edits application code: if the cause is in the code, it names the file to look at and points at the review skills.

Goal: end with a named cause and the output that proves it, or a plain statement of what you could not see and why. "Try restarting it" is not a diagnosis.

Every command that changes state (`terminate`, `suspend`, `resume`, `raise-event`, `rerun`, `run`, `purge`, `scheduler delete`, `scheduler delete-all`, `scheduler import`) is shown to the user with its exact arguments and its consequence (see [Consequences](REFERENCE.md#consequences)), and runs only after the user confirms that command. One confirmation covers one command.

## Execution Order

You MUST follow these phases in order.

1. **Check prerequisites** — see [Prerequisites](#prerequisites). Stop if the Dapr CLI is missing or older than 1.18.
2. **Find the target** — work out the mode (local or Kubernetes), the namespace and the app ID. See [Find the target](#find-the-target).
3. **Triage** — list instances and pick the ones that matter. See [Triage](#triage).
4. **Diagnose** — for each instance, read its history, then its Scheduler reminders, then the sidecar logs, in that order, and match what you see against the symptom table in [REFERENCE.md](REFERENCE.md#symptoms). Stop collecting once the cause is clear.
5. **Propose actions** — state the cause, the evidence for it, and the commands that would fix it. Separate what you saw from what you infer.
6. **Act on confirmation** — run each approved command, then re-check the instance with `dapr workflow history` or `dapr workflow list` to show the result.
7. **Show final message** — see [Final message](#final-message).

## Prerequisites

- Read [`../dapr-shared/prereq-check-dapr-cli.md`](../dapr-shared/prereq-check-dapr-cli.md) and follow it. Listing instances without a state store connection string needs a **1.17 or newer runtime**; on 1.16 `dapr workflow list` needs `--connection-string` and `--table-name` for the actor state store.
- For Kubernetes: `kubectl` pointing at the right cluster. Run `kubectl config current-context` and tell the user which context you will use before any `-k` command. `dapr workflow` and `dapr scheduler` take no `--context` flag: they always use the current context. If it is the wrong cluster, ask the user to switch; do not switch it yourself.
- Kubernetes permissions: list pods and create port-forwards in the app namespace (`dapr workflow`), and the same in the Scheduler namespace, `dapr-system` by default (`dapr scheduler`).

## Find the target

- **Local**: run `dapr list`. Each row is a running sidecar with its app ID. `dapr workflow` connects to the sidecar of the app ID you give it. Reading (`list`, `history`) needs only the sidecar; anything that changes an instance also needs the app's workflow worker connected, and fails with `no workflow worker is connected` otherwise.
- **Kubernetes**: run `dapr list -k --namespace <namespace>` (or `dapr list -k -A` for every namespace). `dapr list` has no `-n` shorthand; `dapr workflow` and `dapr scheduler` do, and every one of those commands then takes `-k -n <namespace>`. With several replicas `dapr list` prints one row per pod. If the Dapr control plane is not in `dapr-system`, also pass `--scheduler-namespace <namespace>` to `dapr scheduler` commands and to `dapr workflow purge --force`.
- Stay with one context, namespace and app ID, and name all three in your answer. `dapr list -k -A` is for finding the app, not a reason to read every app in the cluster; widen only when the user asks.
- The app ID is the one whose sidecar hosts the workflow (the app that registered it). With several replicas, the CLI connects to the first pod it finds for that app ID; that is fine for reading, because every replica reads the same state store.

## Triage

```shell
dapr workflow list -a <app-id> [-k -n <namespace>] -o wide
dapr workflow list -a <app-id> [-k -n <namespace>] -s FAILED -m 24h
dapr workflow list -a <app-id> [-k -n <namespace>] -s RUNNING -w <WorkflowName>
```

The statuses are `RUNNING`, `COMPLETED`, `CONTINUED_AS_NEW`, `FAILED`, `CANCELED`, `TERMINATED`, `PENDING` and `SUSPENDED`. Long lists: filter by status, name (`-w`) and age (`-m`) before reading histories. For `FAILED` instances, `-o wide` shows the failure message: group by it and read one history per group, rather than every history.

## Diagnose

For each instance the user cares about:

1. `dapr workflow history <instance-id> -a <app-id> [-k -n <namespace>]` (add `-o wide` or `-o json` for event IDs, timestamps and full details). The last events tell you where it stopped. For a failure, quote the failing step (the `TaskFailed` error type and message), not only the workflow's top-level failure, which just says it failed. If it failed after a deploy, ask what changed and when, and compare that with the instance's start time: a changed workflow body replaying old history fails where the two diverge.
2. `dapr scheduler list --filter workflow [-k -n <namespace>] -o wide`, then `--filter activity`. Find the rows for the instance: they are the reminders that will wake it up next.
3. Sidecar logs for the instance ID: `kubectl logs <pod> -c daprd -n <namespace> | grep <instance-id>` on Kubernetes, or the `dapr run` output locally.

The full command reference, what each output column means, and the symptom-to-cause table are in [REFERENCE.md](REFERENCE.md).

## Safety rules

- Read-only by default, and never change something to investigate it. Mutating commands follow the confirmation rule in the Overview. State the consequence even when the user will run the command themselves.
- Attribute every finding to the command that produced it. A value you cannot point to is a guess.
- An empty result is not proof. `dapr scheduler` defaults to namespace `default` and answers "No jobs found" for an app whose reminders are in another namespace; `dapr workflow list` answers "No workflow found" for the wrong app ID. Check the namespace and app ID before reporting that nothing exists.
- Do not retry a refusal that cannot change: `is not in a terminal state`, `orchestration has not yet completed`, `cannot rerun from child-workflows`. Retry `no workflow worker is connected` only once the app is up.
- Write no files, except a `dapr scheduler export` the user agreed to.
- Never use `dapr workflow purge --force`, `dapr scheduler delete`, `dapr scheduler delete-all` or `dapr scheduler import` unless the user asks for that exact command after you have explained what it does. `--force` purges outside the workflow state machine and can leave state corrupt; deleting a workflow's Scheduler reminders can leave it stuck forever.
- Before any bulk purge or Scheduler delete, offer `dapr scheduler export -o <file> [-k]` as a backup.
- `dapr workflow purge` without `--force` only removes instances in a terminal state. Before asking, say how many instances a bulk purge (`--all`, `--all-older-than`) will touch. Count them from `dapr workflow list -s <STATUS> -o json` by their `created` time: `-m` keeps instances newer than the cutoff, the opposite of `--all-older-than`.
- The `-x` input flag on `run`, `raise-event` and `rerun` sends the text as a JSON string, never a number or object. Check what the workflow expects before using it (see [REFERENCE.md](REFERENCE.md#dapr-workflow-commands)).
- Never print secrets: connection strings, `DAPR_API_TOKEN`, or component metadata values.

## Final message

End with:

- **Cause**: one or two sentences, and whether it is confirmed or the most likely cause.
- **Evidence**: the history events, Scheduler rows or log lines that support it, quoted briefly, each with the command that produced it.
- **Not seen**: what you could not read and why (no log access, another namespace, a refused command). Leaving it out reads as "nothing else mattered".
- **Done**: the commands that ran, and the state they left the instance in.
- **Next**: what the user still has to do. If the cause is in workflow or activity code, suggest `review-workflow-determinism` or `review-workflow-activity` on that project.
