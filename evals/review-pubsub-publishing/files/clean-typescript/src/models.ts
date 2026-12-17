export interface ParcelEvent {
  parcelId: string;
  status: "dispatched" | "delivered";
  stops: string[];
}

export interface ParcelDigest {
  date: string;
  events: ParcelEvent[];
}
