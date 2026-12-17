import express, { Request, Response } from "express";
import { DaprClient, DaprServer, DaprWorkflowClient, WorkflowRuntime, WorkflowRuntimeStatus } from "@dapr/dapr";
import { leaveRequestWorkflow } from "./workflow";
import { notifyManagerActivity, recordLeaveActivity } from "./activities";
import { LeaveRequest } from "./models";

const LEAVE_INSTANCE_ID = "leave-request";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });
  const daprClient = new DaprClient();
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime
    .registerWorkflow(leaveRequestWorkflow)
    .registerActivity(notifyManagerActivity)
    .registerActivity(recordLeaveActivity);

  app.post("/start", async (req: Request, res: Response) => {
    const input = req.body as LeaveRequest;
    const employeeEmail = input.employee.email.toLowerCase();
    console.log(`Leave request from ${employeeEmail}`);
    const instanceId = await workflowClient.scheduleNewWorkflow(leaveRequestWorkflow, input, LEAVE_INSTANCE_ID);

    // Hold the request open until the workflow is done, then report how it ended.
    let state = await workflowClient.getWorkflowState(instanceId, true);
    while (state && state.runtimeStatus === WorkflowRuntimeStatus.RUNNING) {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      state = await workflowClient.getWorkflowState(instanceId, true);
    }
    res.json({ status: state?.runtimeStatus });
  });

  app.get("/status/:instanceId", async (req: Request, res: Response) => {
    const state = await workflowClient.getWorkflowState(req.params.instanceId, true);
    res.json(state);
  });

  app.post("/terminate/:instanceId", async (req: Request, res: Response) => {
    await workflowClient.terminateWorkflow(req.params.instanceId, null);
    res.json({ status: "terminated" });
  });

  app.post("/cancel/:instanceId", async (req: Request, res: Response) => {
    await daprClient.workflow.terminate(req.params.instanceId);
    res.json({ status: "cancelled" });
  });

  app.post("/purge/:instanceId", async (req: Request, res: Response) => {
    const purged = await workflowClient.purgeWorkflow(req.params.instanceId);
    res.json({ status: purged ? "purged" : "not_found" });
  });

  await server.start();
  await workflowRuntime.start();

  console.log("leave-request is running");
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
