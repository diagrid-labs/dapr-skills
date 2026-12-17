import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import {
  chargeCardActivity,
  lookupCustomerActivity,
  postLedgerEntryActivity,
  sendReminderActivity,
  startFollowUp,
  waitForBankActivity,
} from "./activities";
import { ChargeReceipt, Invoice, ReminderRequest } from "./models";

export const collectInvoiceWorkflow: TWorkflow = async function* (ctx: WorkflowContext, invoice: Invoice): any {
  const receipt: ChargeReceipt = yield ctx.callActivity(chargeCardActivity, invoice);
  yield ctx.callActivity(postLedgerEntryActivity, { invoiceId: invoice.id, chargeId: receipt.chargeId });
  yield ctx.callActivity(waitForBankActivity, { invoiceId: invoice.id, bankReference: receipt.chargeId });

  const reminder: ReminderRequest = yield ctx.callActivity(lookupCustomerActivity, invoice);
  yield ctx.callActivity(sendReminderActivity, reminder);
  yield ctx.callActivity(startFollowUp, invoice);
  return receipt;
};
