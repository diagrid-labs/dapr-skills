export interface ShipmentDispatched {
  shipmentId: string;
  carrier: string;
}

export interface InvoiceRaised {
  invoiceId: string;
  customerEmail: string;
  amount: number;
}

export interface RefundRequested {
  refundId: string;
  invoiceId: string;
  amount: number;
}

export interface CreditNote {
  creditNoteId: string;
  amount: number;
}

export interface ReturnReceived {
  returnId: string;
  sku: string;
}
