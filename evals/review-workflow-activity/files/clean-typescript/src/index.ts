import express, { NextFunction, Request, Response } from "express";
import { DaprServer, DaprWorkflowClient, WorkflowRuntime, WorkflowRuntimeStatus } from "@dapr/dapr";
import { documentApprovalWorkflow, reviewerFanOutWorkflow } from "./workflow";
import { publishDocumentActivity, requestApprovalActivity } from "./activities";
import { ApprovalRequest } from "./models";

const TERMINAL_STATUSES = [WorkflowRuntimeStatus.COMPLETED, WorkflowRuntimeStatus.FAILED, WorkflowRuntimeStatus.TERMINATED];

function requireApiKey(req: Request, res: Response, next: NextFunction): void {
  if (req.header("x-api-key") !== process.env.MANAGEMENT_API_KEY) {
    res.status(401).json({ error: "unauthorized" });
    return;
  }
  next();
}

async function start() {
  const app = express();
  app.use(express.json());
  app.use(requireApiKey);

  const server = new DaprServer({ serverHttp: app });
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime
    .registerWorkflow(documentApprovalWorkflow)
    .registerWorkflow(reviewerFanOutWorkflow)
    .registerActivity(requestApprovalActivity)
    .registerActivity(publishDocumentActivity);

  app.post("/start", async (req: Request, res: Response) => {
    const input = req.body as ApprovalRequest;
    if (typeof input?.id !== "string" || input.id === "") {
      res.status(400).json({ error: "id is required" });
      return;
    }
    const instanceId = await workflowClient.scheduleNewWorkflow(documentApprovalWorkflow, input, input.id);
    res.json({ instance_id: instanceId });
  });

  app.get("/status/:instanceId", async (req: Request, res: Response) => {
    const state = await workflowClient.getWorkflowState(req.params.instanceId, true);
    if (!state) {
      res.status(404).json({ error: "instance not found" });
      return;
    }
    res.json({
      instanceId: state.instanceId,
      name: state.name,
      runtimeStatus: state.runtimeStatus,
      createdAt: state.createdAt,
      lastUpdatedAt: state.lastUpdatedAt,
      serializedOutput: state.serializedOutput,
    });
  });

  app.post("/pause/:instanceId", async (req: Request, res: Response) => {
    await workflowClient.suspendWorkflow(req.params.instanceId);
    res.json({ status: "paused" });
  });

  app.post("/resume/:instanceId", async (req: Request, res: Response) => {
    await workflowClient.resumeWorkflow(req.params.instanceId);
    res.json({ status: "resumed" });
  });

  app.post("/terminate/:instanceId", async (req: Request, res: Response) => {
    await workflowClient.terminateWorkflow(req.params.instanceId, null);
    res.json({ status: "terminated" });
  });

  app.post("/raise-event/:instanceId/:eventName", async (req: Request, res: Response) => {
    await workflowClient.raiseEvent(req.params.instanceId, req.params.eventName, req.body);
    res.json({ status: "event_raised" });
  });

  app.post("/purge/:instanceId", async (req: Request, res: Response) => {
    const state = await workflowClient.getWorkflowState(req.params.instanceId, false);
    if (!state) {
      res.status(404).json({ error: "instance not found" });
      return;
    }
    if (!TERMINAL_STATUSES.includes(state.runtimeStatus)) {
      res.status(409).json({ error: "instance is still running" });
      return;
    }
    const purged = await workflowClient.purgeWorkflow(req.params.instanceId);
    res.json({ status: purged ? "purged" : "not_purged" });
  });

  await server.start();
  await workflowRuntime.start();

  console.log("document-approval is running");
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
