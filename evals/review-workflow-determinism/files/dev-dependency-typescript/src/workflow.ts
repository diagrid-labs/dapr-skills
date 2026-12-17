import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import { assignTicketActivity, pickQueueActivity } from "./activities";
import { Routing, Ticket } from "./models";

export const ticketRoutingWorkflow: TWorkflow = async function* (ctx: WorkflowContext, ticket: Ticket): any {
  const queue: string = yield ctx.callActivity(pickQueueActivity, ticket);
  const routing: Routing = { ticketId: ticket.id, queue, routedAt: Date.now() };
  yield ctx.callActivity(assignTicketActivity, routing);
  return routing;
};
