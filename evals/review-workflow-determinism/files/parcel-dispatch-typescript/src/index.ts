import express, { Request, Response } from "express";
import { DaprServer, DaprWorkflowClient, WorkflowRuntime } from "@dapr/dapr";
import { parcelBatchWorkflow, parcelDispatchWorkflow, parcelMonitorWorkflow } from "./workflow";
import { assignCourierActivity, checkParcelStatusActivity, notifyRecipientActivity } from "./activities";
import { DispatchInput } from "./models";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime
    .registerWorkflow(parcelDispatchWorkflow)
    .registerWorkflow(parcelMonitorWorkflow)
    .registerWorkflow(parcelBatchWorkflow)
    .registerActivity(assignCourierActivity)
    .registerActivity(notifyRecipientActivity)
    .registerActivity(checkParcelStatusActivity);

  app.post("/start", async (req: Request, res: Response) => {
    const input = req.body as DispatchInput;
    const instanceId = await workflowClient.scheduleNewWorkflow(parcelDispatchWorkflow, input, input.id);
    res.json({ instance_id: instanceId });
  });

  await server.start();
  await workflowRuntime.start();

  console.log(`parcel-dispatch is running in ${process.env.DISPATCH_REGION ?? "eu"}`);
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
