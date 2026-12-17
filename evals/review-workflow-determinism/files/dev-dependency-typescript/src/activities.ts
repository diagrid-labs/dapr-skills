import { WorkflowActivityContext } from "@dapr/dapr";
import { Routing, Ticket } from "./models";

export async function pickQueueActivity(_ctx: WorkflowActivityContext, ticket: Ticket): Promise<string> {
  return ticket.priority > 3 ? "escalations" : "general";
}

export async function assignTicketActivity(_ctx: WorkflowActivityContext, routing: Routing): Promise<void> {
  console.log(`ticket ${routing.ticketId} assigned to ${routing.queue}`);
}
