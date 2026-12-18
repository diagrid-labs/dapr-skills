import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import { publishDocumentActivity, requestApprovalActivity } from "./activities";
import { ApprovalDecision, ApprovalRequest, PublishResult } from "./models";

const APPROVAL_EVENT = "approval-event";

export const documentApprovalWorkflow: TWorkflow = async function* (ctx: WorkflowContext, request: ApprovalRequest): any {
  const requestedAt = ctx.getCurrentUtcDateTime();
  ctx.logger.info(`Approval requested for ${request.id} at ${requestedAt.toISOString()}`);

  yield ctx.callActivity(requestApprovalActivity, request);

  const decision: ApprovalDecision = yield ctx.waitForExternalEvent(APPROVAL_EVENT, { timeoutInSeconds: 86400 });

  if (!ctx.isReplaying()) {
    console.log(`Decision for ${request.id}: ${decision.approved}`);
  }

  const result: PublishResult = yield ctx.callActivity(publishDocumentActivity, { ...decision, documentId: request.id });
  return result;
};

export const reviewerFanOutWorkflow: TWorkflow = async function* (ctx: WorkflowContext, request: ApprovalRequest): any {
  // Fan-out through the scheduler, then a bounded loop over the input array.
  const tasks = request.reviewers.map((reviewer) => ctx.callActivity(requestApprovalActivity, { ...request, author: reviewer }));
  yield ctx.whenAll(tasks);

  let confirmed = 0;
  for (const reviewer of request.reviewers) {
    ctx.logger.info(`Reviewer ${reviewer} notified`);
    confirmed++;
  }
  return confirmed;
};
