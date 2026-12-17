import express from "express";
import { DaprServer } from "@dapr/dapr";
import {
  handleHeartbeat,
  handleInvoiceRaised,
  handleRefundRequested,
  handleReturnReceived,
  handleShipmentDispatched,
} from "./handlers";
import {
  HEARTBEAT_TOPIC,
  INVOICE_TOPIC,
  PUBSUB_NAME,
  REFUND_TOPIC,
  RETURNS_TOPIC,
  SHIPMENT_TOPIC,
} from "./topics";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });

  await server.pubsub.subscribe(PUBSUB_NAME, SHIPMENT_TOPIC, handleShipmentDispatched);
  await server.pubsub.subscribe(PUBSUB_NAME, INVOICE_TOPIC, handleInvoiceRaised);
  await server.pubsub.subscribe(PUBSUB_NAME, REFUND_TOPIC, handleRefundRequested);
  await server.pubsub.subscribe(PUBSUB_NAME, HEARTBEAT_TOPIC, handleHeartbeat);

  await server.start();

  await server.pubsub.subscribe(PUBSUB_NAME, RETURNS_TOPIC, handleReturnReceived);
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
