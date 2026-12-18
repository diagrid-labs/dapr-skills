import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import { notifyManagerActivity, recordLeaveActivity } from "./activities";
import { LeaveOutcome, LeaveRequest, ManagerDecision } from "./models";

export const leaveRequestWorkflow: TWorkflow = async function* (ctx: WorkflowContext, request: LeaveRequest): any {
  yield ctx.callActivity(notifyManagerActivity, request);

  // Waits until a manager decision arrives as an external event.
  const decision: ManagerDecision = yield ctx.waitForExternalEvent("manager-decision", { timeoutInSeconds: 604800 });

  const outcome: LeaveOutcome = { employeeId: request.employee.id, approved: decision.approved };
  yield ctx.callActivity(recordLeaveActivity, { ...outcome, decision });
  return outcome;
};
