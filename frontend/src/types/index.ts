export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'customer' | 'officer' | 'investigator' | 'admin';
  is_active: boolean;
  created_at: string;
  phone?: string;
  address?: string;
}

export interface CustomerDashboardStats {
  customer_name: string;
  customer_email: string;
  total_claims: number;
  in_progress: number;
  approved: number;
  action_required: number;
  recent_claims: Array<{
    id: number;
    claim_number: string;
    category: string;
    claim_amount: number;
    status: string;
    incident_date: string;
    created_at: string;
  }>;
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

  // FNOL fields
  contact_email?: string;
  contact_phone?: string;
  incident_time?: string;
  incident_location?: string;
  estimated_damage_amount?: number;
  third_party_involved?: boolean;
  third_party_details?: Record<string, any>;

  // Complexity & Anomaly
  complexity_level?: 'low' | 'medium' | 'high';
  complexity_reasons?: string[];
  ml_anomaly_score?: number;
  ml_is_anomaly?: boolean;
  ml_anomaly_explanation?: any;

  details: Record<string, any>;
  created_at: string;
  updated_at: string;
  risk_score?: number;
  risk_category?: 'low' | 'medium' | 'high';
  documents: DocumentBrief[];
}

export interface FNOLData {
  customer_name: string;
  contact_email?: string;
  contact_phone?: string;
  policy_number: string;
  category: 'motor' | 'property';
  incident_date: string;
  incident_time?: string;
  incident_location: string;
  incident_description: string;
  estimated_damage_amount: number;
  claim_amount?: number;
  third_party_involved: boolean;
  third_party_details?: Record<string, any>;
  details?: Record<string, any>;
}

export interface FNOLResponse {
  claim_id: number;
  claim_number: string;
  registration_status: string;
  customer_name: string;
  policy_number: string;
  category: string;
  incident_date: string;
  estimated_damage_amount: number;
  created_at: string;
  required_documents: string[];
  message: string;
}

export interface ExtractedField {
  id: number;
  field_name: string;
  field_value: string | null;
  confidence: number;
  page_number: number;
  extraction_method: string;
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
  field?: string;
  excerpt?: string;
}

export interface AgentFinding {
  id: number;
  claim_id: number;
  agent_name: string;
  title?: string;
  finding_type: string;
  field: string;
  expected_value: string | null;
  found_value: string | null;
  status: 'consistent' | 'inconsistent' | 'missing' | 'flagged' | 'verified';
  severity: 'low' | 'medium' | 'high';
  explanation: string;
  evidence_docs: AgentEvidenceRef[];
  is_disputed: boolean;
  dispute_reason?: string;
  is_resolved: boolean;
  resolved_by_id?: number;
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
  summary?: string;
  policy_verdict: string;
  evidence_verdict: string;
  risk_verdict: string;
  recommended_action: string;
  complexity_level?: 'low' | 'medium' | 'high';
  complexity_reasons?: string[];
  anomaly_results?: Record<string, any>;
  missing_documents: string[];
  key_findings_summary: RiskFactor[];
  findings?: any[];
  policy_clauses_applied?: any[];
  generated_at: string;
}

export interface ClaimComplexity {
  claim_id: number;
  claim_number: string;
  complexity_level: 'low' | 'medium' | 'high';
  complexity_score: number;
  reasons: string[];
  recommended_reviewer_tier: string;
  metrics: Record<string, any>;
}

export interface ContributingFeature {
  feature: string;
  value: number;
  expected_mean: number;
  z_score: number;
  interpretation: string;
}

export interface AnomalyAnalysis {
  claim_id: number;
  claim_number: string;
  rule_based_anomalies: any[];
  ml_anomaly_detection: {
    is_anomaly: boolean;
    anomaly_score: number;
    decision_score: number;
    algorithm: string;
    contributing_features: ContributingFeature[];
    limitations_disclaimer: string;
    risk_percentile?: number;
    reasons?: string[];
  };
  combined_assessment: string;
  limitations_disclaimer: string;
}

export interface EvidenceLineageNode {
  claim_id: number;
  claim_number: string;
  customer_name: string;
  documents: any[];
  extracted_evidence: any[];
  verification_findings: any[];
  risk_and_anomaly: any;
  human_decisions: any[];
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
  claims_by_status: Array<{ status: string; count: number }>;
  risk_distribution: Array<{ name: string; value: number; color: string }>;
  category_distribution: Array<{ name: string; count: number; color: string }>;
}

export interface AuditLogItem {
  id: number;
  claim_id?: number;
  user_id?: number;
  action: string;
  entity_type: string;
  entity_id?: string;
  details: Record<string, any>;
  timestamp?: string;
  created_at?: string;
  user_email?: string;
  user_name?: string;
}
