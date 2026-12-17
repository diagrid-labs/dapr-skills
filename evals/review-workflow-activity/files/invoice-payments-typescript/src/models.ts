export interface Invoice {
  id: string;
  customer: string;
  amount: number;
  dueDate: Date;
}

export interface ChargeReceipt {
  invoiceId: string;
  chargeId: string;
  amount: number;
}

export interface ReminderRequest {
  invoiceId: string;
  email: string;
}

export interface BankWait {
  invoiceId: string;
  bankReference: string;
}
