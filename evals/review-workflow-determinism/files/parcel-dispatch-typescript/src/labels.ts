import { CourierAssignment } from "./models";

export async function formatLabel(assignment: CourierAssignment): Promise<string> {
  return `${assignment.courier.toUpperCase()}-${assignment.routeId.slice(0, 8)}`;
}
