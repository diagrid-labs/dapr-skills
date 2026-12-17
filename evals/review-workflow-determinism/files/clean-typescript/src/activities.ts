import { DaprClient, WorkflowActivityContext } from "@dapr/dapr";
import { ApprovalRequest, PublishRequest, PublishResult } from "./models";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";
const NOTIFY_URL = process.env.NOTIFY_URL ?? "http://localhost:4000";

export async function requestApprovalActivity(_ctx: WorkflowActivityContext, request: ApprovalRequest): Promise<void> {
  // The document id is the idempotency key, so a retried activity does not notify the reviewers twice.
  const response = await fetch(`${NOTIFY_URL}/approvals`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": request.id },
    body: JSON.stringify({ documentTitle: request.documentTitle, reviewers: request.reviewers }),
  });
  if (!response.ok) {
    throw new Error(`approval request failed with ${response.status}`);
  }
}

export async function publishDocumentActivity(_ctx: WorkflowActivityContext, decision: PublishRequest): Promise<PublishResult> {
  const status = decision.approved ? "published" : "rejected";
  // Saving under the document id is an upsert: running it twice leaves the same record.
  await daprClient.state.save(STATE_STORE, [{ key: decision.documentId, value: { status, reviewer: decision.reviewer } }]);
  return { documentId: decision.documentId, status };
}
