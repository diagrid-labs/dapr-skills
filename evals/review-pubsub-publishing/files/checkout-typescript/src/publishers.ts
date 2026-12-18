import { DaprClient } from "@dapr/dapr";
import { OrderPlaced } from "./models";

const daprClient = new DaprClient();

const PUBSUB_NAME = "pubsub";
const AUDIT_PUBSUB = "order-bus";
const AUDIT_TOPIC = "order-audit";
const SHIPPING_TOPIC = "shipping-requests";
const DAILY_TOPIC = "daily-orders";
const COMPLETED_TOPIC = "order-completed";

export function announceOrder(order: OrderPlaced): void {
  daprClient.pubsub.publish(PUBSUB_NAME, "orders", order);
}

export async function confirmOrder(order: OrderPlaced): Promise<{ status: number }> {
  try {
    await daprClient.pubsub.publish(PUBSUB_NAME, "orders", order);
  } catch (err) {
  }
  return { status: 202 };
}

export async function auditOrder(order: OrderPlaced): Promise<void> {
  await daprClient.pubsub.publish(AUDIT_PUBSUB, AUDIT_TOPIC, order);
}

export async function publishDailyBatch(orders: OrderPlaced[]): Promise<void> {
  await daprClient.pubsub.publish(PUBSUB_NAME, DAILY_TOPIC, orders);
}

export async function requestShipping(order: OrderPlaced): Promise<void> {
  const shippingClient = new DaprClient();
  await shippingClient.pubsub.publish(PUBSUB_NAME, SHIPPING_TOPIC, order);
}

export async function publishWithLogging(order: OrderPlaced): Promise<void> {
  try {
    await daprClient.pubsub.publish(PUBSUB_NAME, AUDIT_TOPIC, order);
  } catch (err) {
    console.error(`publish failed for ${order.orderId}`, err);
    throw err;
  }
}

export async function publishCompleted(order: OrderPlaced): Promise<void> {
  const result = await daprClient.pubsub.publish(PUBSUB_NAME, COMPLETED_TOPIC, {
    orderId: order.orderId,
    items: order.items,
  });
  if (result.error) {
    throw result.error;
  }
}

export function publishCompletedLater(order: OrderPlaced): Promise<unknown> {
  return daprClient.pubsub.publish(PUBSUB_NAME, COMPLETED_TOPIC, { orderId: order.orderId, items: order.items });
}

export function publishCompletedAndLog(order: OrderPlaced): void {
  const payload = { orderId: order.orderId, items: order.items };
  daprClient.pubsub.publish(PUBSUB_NAME, COMPLETED_TOPIC, payload).then((result) => {
    if (result.error) {
      console.error(`completed event not published for ${order.orderId}`, result.error);
    }
  });
}
