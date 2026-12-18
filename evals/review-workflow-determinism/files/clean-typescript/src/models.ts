export interface ApprovalRequest {
  id: string;
  documentTitle: string;
  author: string;
  reviewers: string[];
}

export interface ApprovalDecision {
  approved: boolean;
  reviewer: string;
  comment: string;
}

export interface PublishResult {
  documentId: string;
  status: "published" | "rejected";
}

export interface PublishRequest extends ApprovalDecision {
  documentId: string;
}
