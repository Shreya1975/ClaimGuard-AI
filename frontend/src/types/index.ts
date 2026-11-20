export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'officer' | 'investigator' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface DocumentBrief {
  id: number;
  document_type: string;
  original_filename: string;
  file_size: number;
  mime_type: string;
  uploaded_at: string;
}

export interface Claim {
  id: number;
  claim_number: string;
  policy_id?: number;
  category: 'motor' | 'property';
  customer_name: string;
  policy_number: string;
  claim_amount: number;
  incident_date: string;
  incident_description: string;
  status: 'submitted' | 'extracting' | 'investigating' | 'review_required' | 'escalated' | 'approved_routine' | 'closed';
  details: Record<string, any>;
  created_at: string;
  updated_at: string;
  risk_score?: number;
  risk_category?: 'low' | 'medium' | 'high';
  documents: DocumentBrief[];
}

export interface ExtractedField {
  id: number;
  field_name: string;
  field_value: string | null;
  confidence: number;
  source_page: number;
  validation_status: string;
}

export interface DocumentDetail {
  id: number;
  claim_id: number;
  document_type: string;
  original_filename: string;
  stored_filename: string;
  file_size: number;
  mime_type: string;
  is_ocr_applied: boolean;
  uploaded_at: string;
  extracted_fields: ExtractedField[];
}

export interface AgentEvidenceRef {
  document: string;
  page: number;
  excerpt?: string;
}

export interface AgentFinding {
  id: number;
  claim_id: number;
  agent_name: string;
  finding_type: string;
  field: string;
  expected_value: string | null;
  found_value: string | null;
  status: 'consistent' | 'inconsistent' | 'missing' | 'flagged' | 'verified';
  severity: 'low' | 'medium' | 'high';
  explanation: string;
  evidence_docs: AgentEvidenceRef[];
  is_disputed: boolean;
  is_resolved: boolean;
  created_at: string;
}

export interface AgentRun {
  id: number;
  claim_id: number;
  agent_name: string;
  status: string;
  start_time: string;
  end_time: string | null;
  execution_time_ms: number;
  logs: any[];
}

export interface RiskFactor {
  rule: string;
  points: number;
  max_points: number;
  reason: string;
  severity: 'low' | 'medium' | 'high';
  evidence?: AgentEvidenceRef[];
}

export interface RiskAssessment {
  id: number;
  claim_id: number;
  risk_score: number;
  risk_category: 'low' | 'medium' | 'high';
  factor_breakdown: RiskFactor[];
  explanation: string;
  created_at: string;
}

export interface InvestigationReport {
  id: number;
  claim_id: number;
  executive_summary: string;
  policy_verdict: string;
  evidence_verdict: string;
  risk_verdict: string;
  recommended_action: 'routine_review' | 'request_information' | 'verify_conflict' | 'manual_investigation' | 'escalate';
  missing_documents: string[];
  key_findings_summary: RiskFactor[];
  generated_at: string;
}

export interface AuditLogItem {
  id: number;
  claim_id: number;
  user_id?: number;
  user_name: string;
  action: string;
  entity_type?: string;
  entity_id?: string;
  details: Record<string, any>;
  created_at: string;
}

export interface DashboardStats {
  total_claims: number;
  motor_claims: number;
  property_claims: number;
  pending_investigations: number;
  claims_requiring_review: number;
  approved_claims: number;
  escalated_claims: number;
  low_risk: number;
  medium_risk: number;
  high_risk: number;
  claims_by_status: { status: string; count: number }[];
  risk_distribution: { name: string; value: number; color: string }[];
  category_distribution: { name: string; count: number; color: string }[];
}
