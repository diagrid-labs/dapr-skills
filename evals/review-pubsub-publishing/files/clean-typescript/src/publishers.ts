import { DaprClient } from "@dapr/dapr";
import { DIGEST_TOPIC, PARCEL_TOPIC, PUBSUB_NAME } from "./topics";
import { ParcelDigest, ParcelEvent } from "./models";

const daprClient = new DaprClient();

export async function publishParcelEvent(event: ParcelEvent): Promise<void> {
  const result = await daprClient.pubsub.publish(PUBSUB_NAME, PARCEL_TOPIC, event);
  if (result.error) {
    throw new Error(`parcel event ${event.parcelId} was not published`, { cause: result.error });
  }
}

export async function publishDigest(digest: ParcelDigest): Promise<void> {
  const result = await daprClient.pubsub.publish(PUBSUB_NAME, DIGEST_TOPIC, digest);
  if (result.error) {
    throw new Error(`digest ${digest.date} was not published`, { cause: result.error });
  }
}

export async function publishAll(events: ParcelEvent[]): Promise<void> {
  for (const event of events) {
    await publishParcelEvent(event);
  }
}

export function publishParcelEventLater(event: ParcelEvent): Promise<unknown> {
  return daprClient.pubsub.publish(PUBSUB_NAME, PARCEL_TOPIC, event);
}
