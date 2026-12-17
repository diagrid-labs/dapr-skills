import { DaprClient, WorkflowActivityContext } from "@dapr/dapr";
import { LeaveOutcome, LeaveRequest, ManagerDecision } from "./models";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";

export async function notifyManagerActivity(_ctx: WorkflowActivityContext, request: LeaveRequest): Promise<void> {
  const response = await fetch("https://mail.example.com/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": `leave-${request.employee.id}-${request.startDate}` },
    body: JSON.stringify({ to: "manager@example.com", subject: `Leave request from ${request.employee.name}` }),
  });
  if (!response.ok) {
    throw new Error(`mail failed with ${response.status}`);
  }
}

export async function recordLeaveActivity(
  _ctx: WorkflowActivityContext,
  outcome: LeaveOutcome & { decision: ManagerDecision },
): Promise<void> {
  await daprClient.state.save(STATE_STORE, [{ key: `leave-${outcome.employeeId}`, value: outcome }]);
}
