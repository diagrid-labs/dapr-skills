import { WorkflowContext, TWorkflow } from "@dapr/dapr";
import { reserveStockActivity } from "./activities";
import { Order, OrderReceipt } from "./models";

export const placeOrderWorkflow: TWorkflow = async function* (ctx: WorkflowContext, order: Order): any {
  const placedAt = Date.now();
  const reference = `ORD-${Math.random().toString(36).slice(2, 8)}`;

  const reserved: boolean = yield ctx.callActivity(reserveStockActivity, order);
  if (!reserved) {
    ctx.logger.warn(`Order ${order.id} could not reserve ${order.sku}`);
  }
  const receipt: OrderReceipt = { orderId: order.id, reference, placedAt };
  return receipt;
};
