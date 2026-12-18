import express, { Request, Response } from "express";
import { DaprServer } from "@dapr/dapr";
import {
  announceOrder,
  auditOrder,
  confirmOrder,
  publishCompleted,
  publishCompletedAndLog,
  publishCompletedLater,
  publishDailyBatch,
  publishWithLogging,
  requestShipping,
} from "./publishers";
import { OrderPlaced } from "./models";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });

  app.post("/orders", async (req: Request, res: Response) => {
    const order = req.body as OrderPlaced;
    announceOrder(order);
    const confirmation = await confirmOrder(order);
    await auditOrder(order);
    await requestShipping(order);
    await publishWithLogging(order);
    await publishCompleted(order);
    publishCompletedAndLog(order);
    await publishCompletedLater(order);
    res.status(confirmation.status).json({ orderId: order.orderId });
  });

  app.post("/orders/daily", async (req: Request, res: Response) => {
    await publishDailyBatch(req.body as OrderPlaced[]);
    res.status(202).send();
  });

  await server.start();
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
