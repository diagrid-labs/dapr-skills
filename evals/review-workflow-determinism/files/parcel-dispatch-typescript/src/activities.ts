import { DaprClient, WorkflowActivityContext } from "@dapr/dapr";
import { randomUUID } from "crypto";
import { CourierAssignment, DispatchInput } from "./models";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";

export async function assignCourierActivity(_ctx: WorkflowActivityContext, input: DispatchInput): Promise<CourierAssignment> {
  // Non-deterministic code is expected in an activity: it runs once and the result is recorded.
  const routeId = randomUUID();
  const hour = new Date().getHours();
  const courier = hour < 12 ? "morning-van" : "evening-van";
  await daprClient.state.save(STATE_STORE, [{ key: input.id, value: { courier, routeId } }]);
  return { parcelId: input.id, courier, routeId };
}

export async function notifyRecipientActivity(_ctx: WorkflowActivityContext, assignment: CourierAssignment): Promise<void> {
  const response = await fetch(`${process.env.NOTIFY_URL}/notify`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": assignment.routeId },
    body: JSON.stringify({ parcelId: assignment.parcelId, courier: assignment.courier }),
  });
  if (!response.ok) {
    throw new Error(`notify failed with ${response.status}`);
  }
}

export async function checkParcelStatusActivity(_ctx: WorkflowActivityContext, parcelId: string): Promise<boolean> {
  const stored = await daprClient.state.get(STATE_STORE, parcelId);
  return stored !== undefined && stored !== "";
}
