import { WorkflowActivityContext } from "@dapr/dapr";
import { Order } from "./models";

export async function reserveStockActivity(_ctx: WorkflowActivityContext, order: Order): Promise<boolean> {
  return order.quantity > 0;
}
