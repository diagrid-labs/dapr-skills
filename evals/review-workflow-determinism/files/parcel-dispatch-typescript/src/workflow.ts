import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import { randomUUID } from "crypto";
import { assignCourierActivity, checkParcelStatusActivity, notifyRecipientActivity } from "./activities";
import { formatLabel } from "./labels";
import { CourierAssignment, DispatchInput, DispatchResult, MonitorInput } from "./models";

let dispatchesStarted = 0;

export const parcelDispatchWorkflow: TWorkflow = async function* (ctx: WorkflowContext, input: DispatchInput): any {
  const startedAt = Date.now();
  const trackingNumber = randomUUID();
  const region = process.env.DISPATCH_REGION ?? "eu";
  dispatchesStarted++;
  console.log(`Dispatching parcel ${input.id} (${trackingNumber}) in ${region}`);

  const assignment: CourierAssignment = yield ctx.callActivity(assignCourierActivity, input);

  // Give the courier a moment to confirm before telling the recipient.
  setTimeout(() => ctx.logger.info("courier grace period over"), 5000);

  fetch(`https://courier.example.com/confirm/${assignment.routeId}`).then((response) => response.ok);

  const label = await formatLabel(assignment);
  ctx.logger.info(`Printing ${label}`);

  yield ctx.callActivity(notifyRecipientActivity, assignment);

  const result: DispatchResult = {
    parcelId: input.id,
    courier: assignment.courier,
    dispatchedAt: String(startedAt),
    status: "dispatched",
  };
  return result;
};

export const parcelMonitorWorkflow: TWorkflow = async function* (ctx: WorkflowContext, input: MonitorInput): any {
  while (true) {
    yield ctx.callActivity(checkParcelStatusActivity, input.parcelId);
    yield ctx.createTimer(60);
  }
};

export const parcelBatchWorkflow: TWorkflow = function* (ctx: WorkflowContext, parcels: DispatchInput[]): any {
  // Fan-out through the scheduler, which is correct.
  const tasks = parcels.map((parcel) => ctx.callActivity(assignCourierActivity, parcel));
  const assignments: CourierAssignment[] = yield ctx.whenAll(tasks);

  // A bounded retry loop is fine.
  for (let attempt = 0; attempt < 3; attempt++) {
    const when = ctx.getCurrentUtcDateTime();
    ctx.logger.info(`Batch attempt ${attempt} at ${when.toISOString()}`);
  }
  return assignments.length;
};
