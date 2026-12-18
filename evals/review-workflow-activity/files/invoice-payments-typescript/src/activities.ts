import { DaprClient, DaprWorkflowClient, HttpMethod, WorkflowActivityContext } from "@dapr/dapr";
import { BankWait, ChargeReceipt, Invoice, ReminderRequest } from "./models";
import { collectInvoiceWorkflow } from "./workflow";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";
const PAYMENTS_URL = "https://payments.example.com";
const MAIL_URL = "https://mail.example.com";

let chargesProcessed = 0;

export async function chargeCardActivity(_ctx: WorkflowActivityContext, invoice: Invoice): Promise<ChargeReceipt> {
  const response = await fetch(`${PAYMENTS_URL}/charges`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ customer: invoice.customer, amount: invoice.amount }),
  });
  const charge = (await response.json()) as { id: string };
  chargesProcessed++;
  return { invoiceId: invoice.id, chargeId: charge.id, amount: invoice.amount };
}

export async function sendReminderActivity(_ctx: WorkflowActivityContext, request: ReminderRequest): Promise<void> {
  try {
    await fetch(`${MAIL_URL}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": `reminder-${request.invoiceId}` },
      body: JSON.stringify({ to: request.email, template: "payment-reminder" }),
    });
  } catch (err) {
    console.log(`reminder for ${request.invoiceId} failed: ${err}`);
  }
}

export async function startFollowUp(_ctx: WorkflowActivityContext, invoice: Invoice): Promise<void> {
  const client = new DaprWorkflowClient();
  await client.scheduleNewWorkflow(collectInvoiceWorkflow, invoice, `${invoice.id}-follow-up`);
}

export async function waitForBankActivity(_ctx: WorkflowActivityContext, wait: BankWait): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 600000));
  console.log(`bank reference ${wait.bankReference} settled for ${wait.invoiceId}`);
}

export async function postLedgerEntryActivity(_ctx: WorkflowActivityContext, entry: any): Promise<{ posted: boolean }> {
  // Saving under the invoice id is an upsert, so running it twice leaves the same record.
  await daprClient.state.save(STATE_STORE, [{ key: `ledger-${entry.invoiceId}`, value: entry }]);
  return { posted: true };
}

export async function lookupCustomerActivity(_ctx: WorkflowActivityContext, invoice: Invoice): Promise<ReminderRequest> {
  // A read-only invoke: it computes a value and records nothing.
  const result = await daprClient.invoker.invoke("crm-service", `customers/${invoice.customer}`, HttpMethod.GET);
  return result as unknown as ReminderRequest;
}
