import { DaprClient, DaprPubSubStatusEnum } from "@dapr/dapr";
import { ReorderRequested, StockLevelChanged } from "./models";
import { AUDIT_TOPIC, PUBSUB_NAME } from "./topics";

const daprClient = new DaprClient();

const STATE_STORE = "statestore";

const seenReorders = new Set<string>();

export async function handleStockLevelChanged(data: unknown): Promise<DaprPubSubStatusEnum> {
  let change: StockLevelChanged;
  try {
    change = readStockLevel(data);
  } catch (err) {
    console.error("stock event could not be read", err);
    return DaprPubSubStatusEnum.DROP;
  }
  try {
    await daprClient.state.save(STATE_STORE, [{ key: `${change.warehouse}:${change.sku}`, value: change }]);
    return DaprPubSubStatusEnum.SUCCESS;
  } catch (err) {
    console.error(`stock level for ${change.sku} not saved`, err);
    return DaprPubSubStatusEnum.RETRY;
  }
}

export async function handleReorderRequested(data: unknown): Promise<DaprPubSubStatusEnum> {
  const reorder = data as ReorderRequested;
  if (seenReorders.has(reorder.reorderId)) {
    return DaprPubSubStatusEnum.SUCCESS;
  }
  try {
    await daprClient.pubsub.publish(PUBSUB_NAME, AUDIT_TOPIC, reorder);
    seenReorders.add(reorder.reorderId);
  } catch (err) {
    console.error(`reorder ${reorder.reorderId} not audited`, err);
    return DaprPubSubStatusEnum.RETRY;
  }
  return DaprPubSubStatusEnum.SUCCESS;
}

export async function handleAudit(data: unknown): Promise<DaprPubSubStatusEnum> {
  console.log("audit event", data);
  return DaprPubSubStatusEnum.SUCCESS;
}

function readStockLevel(data: unknown): StockLevelChanged {
  const change = data as Partial<StockLevelChanged> | null;
  if (!change || typeof change.sku !== "string" || typeof change.quantity !== "number") {
    throw new Error("not a stock level event");
  }
  return change as StockLevelChanged;
}
