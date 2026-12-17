import express from "express";
import { DaprServer } from "@dapr/dapr";
import { handleAudit, handleReorderRequested, handleStockLevelChanged } from "./handlers";
import { AUDIT_TOPIC, PUBSUB_NAME, REORDER_TOPIC, STOCK_TOPIC } from "./topics";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });

  await server.pubsub.subscribe(PUBSUB_NAME, STOCK_TOPIC, handleStockLevelChanged);
  await server.pubsub.subscribe(PUBSUB_NAME, REORDER_TOPIC, handleReorderRequested);
  await server.pubsub.subscribe(PUBSUB_NAME, AUDIT_TOPIC, handleAudit);

  await server.start();
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
