export interface Employee {
  id: string;
  name: string;
  email: string;
}

export interface LeaveRequest {
  employee: Employee;
  days: number;
  startDate: string;
}

export interface ManagerDecision {
  approved: boolean;
  manager: string;
}

export interface LeaveOutcome {
  employeeId: string;
  approved: boolean;
}
