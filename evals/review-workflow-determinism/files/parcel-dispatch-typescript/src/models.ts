export interface DispatchInput {
  id: string;
  destination: string;
  weightKg: number;
}

export interface CourierAssignment {
  parcelId: string;
  courier: string;
  routeId: string;
}

export interface DispatchResult {
  parcelId: string;
  courier: string;
  dispatchedAt: string;
  status: string;
}

export interface MonitorInput {
  parcelId: string;
}
