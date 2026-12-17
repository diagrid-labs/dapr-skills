export interface Ticket {
  id: string;
  subject: string;
  priority: number;
}

export interface Routing {
  ticketId: string;
  queue: string;
  routedAt: number;
}
