import express, { Request, Response } from "express";
import { DaprServer } from "@dapr/dapr";
import { publishAll, publishDigest, publishParcelEvent } from "./publishers";
import { ParcelDigest, ParcelEvent } from "./models";

async function start() {
  const app = express();
  app.use(express.json());

  const server = new DaprServer({ serverHttp: app });

  app.post("/parcels", async (req: Request, res: Response) => {
    try {
      await publishParcelEvent(req.body as ParcelEvent);
      res.status(202).send();
    } catch (err) {
      console.error(err);
      res.status(503).json({ error: "event not published" });
    }
  });

  app.post("/parcels/batch", async (req: Request, res: Response) => {
    try {
      await publishAll(req.body as ParcelEvent[]);
      res.status(202).send();
    } catch (err) {
      console.error(err);
      res.status(503).json({ error: "batch not published" });
    }
  });

  app.post("/digests", async (req: Request, res: Response) => {
    try {
      await publishDigest(req.body as ParcelDigest);
      res.status(202).send();
    } catch (err) {
      console.error(err);
      res.status(503).json({ error: "digest not published" });
    }
  });

  await server.start();
}

start().catch((err) => {
  console.error(err);
  process.exit(1);
});
