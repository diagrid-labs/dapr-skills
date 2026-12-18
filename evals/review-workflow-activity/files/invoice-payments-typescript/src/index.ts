import express, { Request, Response } from "express";
import { DaprServer, DaprWorkflowClient, WorkflowRuntime } from "@dapr/dapr";
import { collectInvoiceWorkflow } from "./workflow";
import {
  chargeCardActivity,
  lookupCustomerActivity,
  postLedgerEntryActivity,
  sendReminderActivity,
  startFollowUp,
  waitForBankActivity,
} from "./activities";
import { Invoice } from "./models";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime
    .registerWorkflow(collectInvoiceWorkflow)
    .registerActivity(chargeCardActivity)
    .registerActivity(sendReminderActivity)
    .registerActivity(startFollowUp)
    .registerActivity(waitForBankActivity)
    .registerActivity(postLedgerEntryActivity)
    .registerActivity(lookupCustomerActivity);

  app.post("/start", async (req: Request, res: Response) => {
    const input = req.body as Invoice;
    const instanceId = await workflowClient.scheduleNewWorkflow(collectInvoiceWorkflow, input, input.id);
    res.json({ instance_id: instanceId });
  });

  await server.start();
  await workflowRuntime.start();

  console.log("invoice-payments is running");
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
