import express from "express";
import { DaprClient, DaprPubSubStatusEnum, DaprServer } from "@dapr/dapr";
import {
  handleHeartbeat,
  handleInvoiceRaised,
  handleRefundRequested,
  handleReturnReceived,
  handleShipmentDispatched,
} from "./handlers";
import { CreditNote } from "./models";
import {
  CREDIT_TOPIC,
  HEARTBEAT_TOPIC,
  INVOICE_TOPIC,
  PUBSUB_NAME,
  REFUND_TOPIC,
  RETURNS_TOPIC,
  SHIPMENT_TOPIC,
} from "./topics";

const daprClient = new DaprClient();

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });

  await server.pubsub.subscribe(PUBSUB_NAME, SHIPMENT_TOPIC, handleShipmentDispatched);
  await server.pubsub.subscribe(PUBSUB_NAME, INVOICE_TOPIC, handleInvoiceRaised);
  await server.pubsub.subscribe(PUBSUB_NAME, REFUND_TOPIC, handleRefundRequested);
  await server.pubsub.subscribe(PUBSUB_NAME, HEARTBEAT_TOPIC, handleHeartbeat);

  await server.pubsub.subscribe(PUBSUB_NAME, CREDIT_TOPIC, async (data: unknown) => {
    const note = data as CreditNote;
    if (note.amount === 0) {
      console.log(`credit note ${note.creditNoteId} is empty, skipping`);
      return;
    }
    try {
      await daprClient.state.save("statestore", [{ key: `credit-${note.creditNoteId}`, value: note }]);
      return DaprPubSubStatusEnum.SUCCESS;
    } catch (err) {
      console.error(`credit note ${note.creditNoteId} not saved`, err);
      return "retry";
    }
  });

  await server.start();

  await server.pubsub.subscribe(PUBSUB_NAME, RETURNS_TOPIC, handleReturnReceived);
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
