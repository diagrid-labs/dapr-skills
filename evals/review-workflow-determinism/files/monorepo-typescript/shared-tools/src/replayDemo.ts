import { WorkflowContext, TWorkflow } from "@dapr/dapr";

// A demo workflow for the tooling team's training sessions. This package does not run a
// Dapr app: it only borrows the SDK's types, so the SDK is a devDependency here.
export const replayDemoWorkflow: TWorkflow = async function* (ctx: WorkflowContext, label: string): any {
  const stamp = Date.now();
  ctx.logger.info(`demo ${label} at ${stamp}`);
  return stamp;
};
