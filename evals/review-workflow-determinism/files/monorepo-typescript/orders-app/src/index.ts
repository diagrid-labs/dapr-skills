import express, { Request, Response } from "express";
import { DaprServer, DaprWorkflowClient, WorkflowRuntime } from "@dapr/dapr";
import { placeOrderWorkflow } from "./workflow";
import { reserveStockActivity } from "./activities";
import { Order } from "./models";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime.registerWorkflow(placeOrderWorkflow).registerActivity(reserveStockActivity);

  app.post("/start", async (req: Request, res: Response) => {
    const input = req.body as Order;
    const instanceId = await workflowClient.scheduleNewWorkflow(placeOrderWorkflow, input, input.id);
    res.json({ instance_id: instanceId });
  });

  await server.start();
  await workflowRuntime.start();
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
