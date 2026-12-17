const express = require("express");
const { DaprServer, DaprWorkflowClient, WorkflowRuntime } = require("@dapr/dapr");
const { meterReadingWorkflow } = require("./workflow");
const { validateReadingActivity, storeReadingActivity } = require("./activities");

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });
  const workflowClient = new DaprWorkflowClient();
  const workflowRuntime = new WorkflowRuntime();

  workflowRuntime
    .registerWorkflow(meterReadingWorkflow)
    .registerActivity(validateReadingActivity)
    .registerActivity(storeReadingActivity);

  app.post("/start", async (req, res) => {
    const instanceId = await workflowClient.scheduleNewWorkflow(meterReadingWorkflow, req.body, req.body.meterId);
    res.json({ instance_id: instanceId });
  });

  await server.start();
  await workflowRuntime.start();
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
