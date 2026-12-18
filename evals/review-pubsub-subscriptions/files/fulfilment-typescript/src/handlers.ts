import { DaprClient, DaprPubSubStatusEnum } from "@dapr/dapr";
import { InvoiceRaised, RefundRequested, ReturnReceived, ShipmentDispatched } from "./models";
import { PUBSUB_NAME, REFUND_ISSUED_TOPIC } from "./topics";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";
const MAILER_URL = process.env.MAILER_URL ?? "http://localhost:8025/send";

const processedRefunds = new Set<string>();

export async function handleShipmentDispatched(data: unknown): Promise<DaprPubSubStatusEnum> {
  const shipment = data as ShipmentDispatched;
  try {
    await daprClient.state.save(STATE_STORE, [{ key: shipment.shipmentId, value: shipment }]);
  } catch (err) {
    console.error(`could not record shipment ${shipment.shipmentId}`, err);
  }
  return DaprPubSubStatusEnum.SUCCESS;
}

export async function handleInvoiceRaised(data: unknown): Promise<DaprPubSubStatusEnum> {
  const invoice = data as InvoiceRaised;
  if (!invoice.customerEmail) {
    console.error(`invoice ${invoice.invoiceId} has no customerEmail`);
    return DaprPubSubStatusEnum.DROP;
  }
  try {
    await fetch(MAILER_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to: invoice.customerEmail, subject: `Invoice ${invoice.invoiceId}` }),
    });
    return DaprPubSubStatusEnum.SUCCESS;
  } catch (err) {
    console.error(`mail for invoice ${invoice.invoiceId} failed`, err);
    return DaprPubSubStatusEnum.RETRY;
  }
}

export async function handleRefundRequested(data: unknown): Promise<DaprPubSubStatusEnum> {
  let refund: RefundRequested;
  try {
    refund = parseRefund(data);
  } catch (err) {
    console.error("refund event could not be read", err);
    return DaprPubSubStatusEnum.DROP;
  }
  if (processedRefunds.has(refund.refundId)) {
    return DaprPubSubStatusEnum.SUCCESS;
  }
  try {
    await daprClient.pubsub.publish(PUBSUB_NAME, REFUND_ISSUED_TOPIC, refund);
    processedRefunds.add(refund.refundId);
    return DaprPubSubStatusEnum.SUCCESS;
  } catch (err) {
    console.error(`refund ${refund.refundId} not issued`, err);
    return DaprPubSubStatusEnum.RETRY;
  }
}

export async function handleHeartbeat(data: unknown): Promise<DaprPubSubStatusEnum> {
  console.log("heartbeat", data);
  return DaprPubSubStatusEnum.SUCCESS;
}

export async function handleReturnReceived(data: unknown): Promise<DaprPubSubStatusEnum> {
  const received = data as ReturnReceived;
  try {
    await daprClient.state.save(STATE_STORE, [{ key: `return-${received.returnId}`, value: received }]);
    return DaprPubSubStatusEnum.SUCCESS;
  } catch (err) {
    console.error(`return ${received.returnId} not recorded`, err);
    return DaprPubSubStatusEnum.RETRY;
  }
}

function parseRefund(data: unknown): RefundRequested {
  const refund = data as Partial<RefundRequested> | null;
  if (!refund || typeof refund.refundId !== "string" || typeof refund.amount !== "number") {
    throw new Error("not a refund event");
  }
  return refund as RefundRequested;
}
