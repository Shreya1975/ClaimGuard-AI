import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  Car, 
  Home, 
  FileText, 
  UploadCloud, 
  Bot, 
  CheckCircle2, 
  AlertTriangle, 
  ShieldAlert, 
  History, 
  UserCheck, 
  RefreshCw,
  Trash2,
  Phone,
  Mail,
  MapPin,
  Clock,
  Calendar,
  Users,
  Activity,
  Zap,
  Layers,
  ArrowRight,
  GitBranch,
  Check,
  X
} from 'lucide-react';
import { 
  claimsService, 
  documentsService, 
  investigationService, 
  reviewService,
  auditService 
} from '../services/api';
import { 
  Claim, 
  DocumentDetail, 
  AgentFinding, 
  RiskAssessment, 
  InvestigationReport,
  ClaimComplexity,
  AnomalyAnalysis,
  EvidenceLineageNode,
  AuditLogItem 
} from '../types';

export const ClaimDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [documents, setDocuments] = useState<DocumentDetail[]>([]);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [complexity, setComplexity] = useState<ClaimComplexity | null>(null);
  const [anomalyAnalysis, setAnomalyAnalysis] = useState<AnomalyAnalysis | null>(null);
  const [lineage, setLineage] = useState<EvidenceLineageNode | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);

  const [activeTab, setActiveTab] = useState<
    'overview' | 'documents' | 'investigation' | 'anomaly' | 'risk' | 'lineage' | 'report' | 'review' | 'audit'
  >('overview');

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [investigating, setInvestigating] = useState(false);
  const [docType, setDocType] = useState('other');

  // Human Review Form State
  const [reviewDecision, setReviewDecision] = useState('approved');
  const [approvedAmount, setApprovedAmount] = useState<number | ''>('');
  const [reviewNotes, setReviewNotes] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewSuccessMsg, setReviewSuccessMsg] = useState('');

  const loadClaimData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [
        claimData, 
        docsData,
        findingsData,
        compData,
        anomalyData,
        lineageData,
        auditData
      ] = await Promise.all([
        claimsService.getById(id),
        documentsService.list(id),
        investigationService.getFindings(id).catch(() => []),
        claimsService.getComplexity(id).catch(() => null),
        claimsService.getAnomalyAnalysis(id).catch(() => null),
        claimsService.getEvidenceLineage(id).catch(() => null),
        auditService.getLogs(id).catch(() => [])
      ]);

      setClaim(claimData);
      setDocuments(docsData);
      setFindings(findingsData);
      setComplexity(compData);
      setAnomalyAnalysis(anomalyData);
      setLineage(lineageData);
      setAuditLogs(auditData);

      // Load risk assessment and report if available
      try {
        const ra = await investigationService.getRiskAssessment(id);
        setRiskAssessment(ra);
      } catch {}

      try {
        const rep = await investigationService.getReport(id);
        setReport(rep);
      } catch {}

      if (claimData.claim_amount && approvedAmount === '') {
        setApprovedAmount(claimData.claim_amount);
      }
    } catch (e) {
      console.error('Failed to load claim data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadClaimData();
  }, [id]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!id || !e.target.files?.length) return;
    try {
      setUploading(true);
      const files = Array.from(e.target.files);
      await documentsService.upload(id, files, docType);
      await loadClaimData();
    } catch (err) {
      console.error('Failed to upload documents:', err);
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (docId: number) => {
    if (!window.confirm('Delete this supporting document?')) return;
    try {
      await documentsService.delete(docId);
      await loadClaimData();
    } catch (err) {
      console.error('Delete doc failed:', err);
    }
  };

  const handleTriggerInvestigation = async () => {
    if (!id) return;
    try {
      setInvestigating(true);
      await investigationService.trigger(id);
      await loadClaimData();
      setActiveTab('investigation');
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to trigger investigation');
    } finally {
      setInvestigating(false);
    }
  };

  const handleFindingAction = async (findingId: number, action: 'accept' | 'dispute' | 'resolve') => {
    if (!id) return;
    const comment = prompt(`Enter ${action} notes/justification:`) || undefined;
    try {
      await investigationService.updateFinding(id, findingId, action, comment);
      await loadClaimData();
    } catch (e) {
      console.error('Finding update failed:', e);
    }
  };

  const handleSubmitReviewDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) return;
    setSubmittingReview(true);
    setReviewSuccessMsg('');

    try {
      await reviewService.submitDecision(id, {
        decision_type: reviewDecision,
        notes: reviewNotes || `Adjudicated as ${reviewDecision.replace('_', ' ')}.`,
        requested_items: reviewDecision === 'request_info' ? ['Original repair tax invoice', 'Vehicle surveyor inspection report'] : []
      });
      setReviewSuccessMsg(`Claim adjudication successfully recorded as "${reviewDecision.toUpperCase()}".`);
      await loadClaimData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to submit review decision');
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Loading Claim Dossier & AI Intelligence...</p>
      </div>
    );
  }

  if (!claim) {
    return (
      <div className="text-center py-12 text-slate-500">
        <p>Claim record not found.</p>
        <Link to="/claims" className="text-brand-600 text-xs font-semibold mt-2 inline-block">← Back to Claims Directory</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner Card */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 border border-brand-200 px-2.5 py-0.5 rounded">
              {claim.claim_number}
            </span>

            <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize ${
              claim.status === 'review_required' 
                ? 'bg-amber-50 text-amber-700 border border-amber-200'
                : claim.status === 'approved_routine'
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                : claim.status === 'escalated'
                ? 'bg-purple-50 text-purple-700 border border-purple-200'
                : 'bg-slate-100 text-slate-700'
            }`}>
              {claim.status.replace('_', ' ')}
            </span>

            {/* Complexity Badge */}
            <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
              complexity?.complexity_level === 'high'
                ? 'bg-purple-100 text-purple-800 border border-purple-200'
                : complexity?.complexity_level === 'medium'
                ? 'bg-blue-100 text-blue-800 border border-blue-200'
                : 'bg-slate-100 text-slate-700'
            }`}>
              {complexity?.complexity_level || claim.complexity_level || 'low'} Complexity
            </span>

            {/* ML Outlier Badge */}
            {claim.ml_is_anomaly && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                <Zap className="w-3 h-3 text-amber-600" /> ML Statistical Outlier
              </span>
            )}
          </div>

          <h1 className="text-xl font-bold text-slate-900">{claim.customer_name}</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Policy Schedule #{claim.policy_number} • Incident Date: {claim.incident_date} {claim.incident_time ? `(${claim.incident_time})` : ''}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadClaimData}
            className="p-2 text-slate-400 hover:text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50"
            title="Refresh Dossier"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>

          <button
            onClick={handleTriggerInvestigation}
            disabled={investigating || documents.length === 0}
            className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm shadow-brand-900/20 disabled:opacity-60 transition-colors"
          >
            <Bot className={`w-4 h-4 ${investigating ? 'animate-bounce' : ''}`} />
            {investigating ? 'Executing 5 Agents...' : 'Run 5-Agent Investigation →'}
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center gap-1 border-b border-slate-200 pb-2 text-xs font-medium overflow-x-auto">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap ${
            activeTab === 'overview' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          FNOL Overview
        </button>

        <button
          onClick={() => setActiveTab('documents')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'documents' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          Supporting Documents ({documents.length})
        </button>

        <button
          onClick={() => setActiveTab('investigation')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'investigation' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <Bot className="w-3.5 h-3.5" /> 5-Agent Pipeline
        </button>

        <button
          onClick={() => setActiveTab('anomaly')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'anomaly' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <Zap className="w-3.5 h-3.5 text-amber-500" /> Hybrid Anomaly Detection
        </button>

        <button
          onClick={() => setActiveTab('risk')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'risk' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <ShieldAlert className="w-3.5 h-3.5 text-rose-500" /> Explainable Risk Score
        </button>

        <button
          onClick={() => setActiveTab('lineage')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'lineage' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <GitBranch className="w-3.5 h-3.5 text-indigo-500" /> Evidence Traceability
        </button>

        <button
          onClick={() => setActiveTab('report')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'report' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <FileText className="w-3.5 h-3.5 text-blue-500" /> Investigation Dossier
        </button>

        <button
          onClick={() => setActiveTab('review')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'review' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <UserCheck className="w-3.5 h-3.5 text-emerald-500" /> Human Review
        </button>

        <button
          onClick={() => setActiveTab('audit')}
          className={`px-3 py-1.5 rounded-lg transition-colors whitespace-nowrap flex items-center gap-1.5 ${
            activeTab === 'audit' ? 'bg-brand-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          <History className="w-3.5 h-3.5 text-slate-500" /> Audit Ledger
        </button>
      </div>

      {/* TAB 1: OVERVIEW & FNOL */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column: FNOL Particulars */}
          <div className="lg:col-span-2 bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-5">
            <h2 className="text-xs font-bold text-slate-500 uppercase tracking-wider flex items-center gap-2">
              <Users className="w-4 h-4 text-brand-600" /> FNOL Intake & Incident Information
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Insurance Category</span>
                <span className="font-semibold text-slate-800 uppercase flex items-center gap-1.5">
                  {claim.category === 'motor' ? <Car className="w-3.5 h-3.5 text-brand-600" /> : <Home className="w-3.5 h-3.5 text-indigo-600" />}
                  {claim.category} Insurance
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Declared Claim Amount</span>
                <span className="font-mono text-sm font-bold text-slate-900">
                  INR {claim.claim_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Estimated Damage Amount</span>
                <span className="font-mono text-sm font-semibold text-slate-800">
                  INR {(claim.estimated_damage_amount || claim.claim_amount).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Incident Date & Time</span>
                <span className="font-medium text-slate-800">
                  {claim.incident_date} {claim.incident_time ? `at ${claim.incident_time}` : ''}
                </span>
              </div>

              <div className="sm:col-span-2 p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Incident Location</span>
                <span className="font-medium text-slate-800 flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-rose-500 shrink-0" />
                  {claim.incident_location || 'Not declared'}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Customer Contact Email</span>
                <span className="font-medium text-slate-800 flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-slate-400" />
                  {claim.contact_email || 'Not on file'}
                </span>
              </div>

              <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <span className="text-slate-400 block mb-0.5">Customer Contact Phone</span>
                <span className="font-medium text-slate-800 flex items-center gap-1.5">
                  <Phone className="w-3.5 h-3.5 text-slate-400" />
                  {claim.contact_phone || 'Not on file'}
                </span>
              </div>

              {claim.category === 'motor' ? (
                <>
                  <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                    <span className="text-slate-400 block mb-0.5">Vehicle Registration (RC)</span>
                    <span className="font-mono font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                      {claim.details?.vehicle_registration || 'Not Declared'}
                    </span>
                  </div>
                  <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                    <span className="text-slate-400 block mb-0.5">Vehicle Make & Model</span>
                    <span className="font-medium text-slate-800">{claim.details?.vehicle_model || 'Standard LMV'}</span>
                  </div>
                </>
              ) : (
                <>
                  <div className="sm:col-span-2 p-3 bg-slate-50 rounded-lg border border-slate-100">
                    <span className="text-slate-400 block mb-0.5">Property Site Address</span>
                    <span className="font-medium text-slate-800">{claim.details?.property_address || 'Not Declared'}</span>
                  </div>
                  <div className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                    <span className="text-slate-400 block mb-0.5">Property Type</span>
                    <span className="font-medium text-slate-800">{claim.details?.property_type || 'Residential Apartment'}</span>
                  </div>
                </>
              )}
            </div>

            {/* Third Party Liability Details */}
            <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900">Third-Party Involvement:</span>
                <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                  claim.third_party_involved ? 'bg-amber-100 text-amber-800' : 'bg-slate-200 text-slate-600'
                }`}>
                  {claim.third_party_involved ? 'YES (Multi-Party Liability)' : 'NO (Single-Party Incident)'}
                </span>
              </div>
              {claim.third_party_involved && claim.third_party_details && (
                <div className="text-[11px] text-slate-600 bg-white p-2.5 rounded border border-slate-200 space-y-1">
                  <div><strong>Party Name:</strong> {claim.third_party_details.driver_name || 'N/A'}</div>
                  <div><strong>Asset Involved:</strong> {claim.third_party_details.vehicle_or_property || claim.third_party_details.vehicle || 'N/A'}</div>
                  <div><strong>Contact Phone:</strong> {claim.third_party_details.phone || 'N/A'}</div>
                </div>
              )}
            </div>

            <div>
              <span className="text-slate-400 block text-xs mb-1">Reported Incident Narrative</span>
              <p className="text-xs text-slate-700 bg-slate-50 p-3 rounded-lg border border-slate-100 leading-relaxed">
                {claim.incident_description}
              </p>
            </div>
          </div>

          {/* Right Column: Claim Complexity Classification */}
          <div className="space-y-6">
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                  <Layers className="w-4 h-4 text-purple-600" /> Claim Complexity Tier
                </h3>
                <span className={`px-2.5 py-1 rounded-md text-xs font-bold uppercase ${
                  complexity?.complexity_level === 'high'
                    ? 'bg-purple-100 text-purple-800 border border-purple-200'
                    : complexity?.complexity_level === 'medium'
                    ? 'bg-blue-100 text-blue-800 border border-blue-200'
                    : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                }`}>
                  {complexity?.complexity_level || 'LOW'} Complexity
                </span>
              </div>

              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between text-slate-600">
                  <span>Complexity Evaluation Score:</span>
                  <span className="font-mono font-bold text-slate-900">{complexity?.complexity_score || 15}/100</span>
                </div>
                <div className="w-full bg-slate-100 rounded-full h-2">
                  <div 
                    className={`h-2 rounded-full ${
                      (complexity?.complexity_score || 15) >= 60 ? 'bg-purple-600' :
                      (complexity?.complexity_score || 15) >= 30 ? 'bg-blue-600' : 'bg-emerald-500'
                    }`}
                    style={{ width: `${complexity?.complexity_score || 15}%` }}
                  />
                </div>
              </div>

              <div className="border-t border-slate-100 pt-3 text-xs space-y-1.5">
                <span className="font-semibold text-slate-800 block mb-1">Assigned Routing Tier:</span>
                <p className="text-slate-600 bg-purple-50/50 p-2.5 rounded-lg border border-purple-100">
                  👤 <strong>{complexity?.recommended_reviewer_tier || 'Claims Operations Officer'}</strong>
                </p>
              </div>

              <div className="border-t border-slate-100 pt-3 text-xs space-y-2">
                <span className="font-semibold text-slate-800 block">Contributing Complexity Factors:</span>
                <ul className="space-y-1.5 text-slate-600">
                  {(complexity?.reasons || [
                    "Standard financial exposure within fast-track limit.",
                    "Single-party domestic loss without commercial disputes."
                  ]).map((r, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-purple-500 mt-1.5 shrink-0" />
                      <span>{r}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Quick Actions Card */}
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm text-xs space-y-3">
              <h3 className="font-bold text-slate-900">Next Recommended Action</h3>
              <p className="text-slate-600">
                {report ? report.recommended_action.replace('_', ' ').toUpperCase() : 'Execute 5-agent investigation to generate recommendations.'}
              </p>
              <button
                onClick={() => setActiveTab('review')}
                className="w-full py-2 px-3 bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold rounded-lg text-center transition-colors"
              >
                Go to Adjudication & Human Review →
              </button>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: SUPPORTING DOCUMENTS & OCR EXTRACTION */}
      {activeTab === 'documents' && (
        <div className="space-y-6">
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Ingested Supporting Documents ({documents.length})</h2>
                <p className="text-xs text-slate-500">Processed by PyMuPDF and Tesseract OCR engine with page-level citations</p>
              </div>

              <div className="flex items-center gap-2">
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="text-xs py-1.5 px-2 border border-slate-200 rounded-md bg-slate-50 text-slate-700"
                >
                  <option value="policy">Policy Schedule</option>
                  <option value="claim_form">Claim Form</option>
                  <option value="rc">RC (Vehicle Reg)</option>
                  <option value="fir">Police FIR</option>
                  <option value="repair_estimate">Repair Estimate</option>
                  <option value="repair_invoice">Repair Invoice</option>
                  <option value="ownership_proof">Title Deed</option>
                  <option value="incident_report">Surveyor Report</option>
                  <option value="other">Other</option>
                </select>

                <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 bg-brand-50 hover:bg-brand-100 text-brand-700 rounded-lg text-xs font-semibold transition-colors">
                  <UploadCloud className="w-3.5 h-3.5" />
                  {uploading ? 'Uploading...' : 'Attach Document'}
                  <input type="file" multiple onChange={handleFileUpload} className="hidden" />
                </label>
              </div>
            </div>

            {documents.length === 0 ? (
              <div className="text-center py-8 text-slate-400 text-xs">
                No documents uploaded yet. Please attach claim files.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {documents.map((doc) => (
                  <div key={doc.id} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/50 flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3 truncate">
                      <div className="p-2 rounded-lg bg-white border border-slate-200 text-brand-600 shrink-0">
                        <FileText className="w-4 h-4" />
                      </div>
                      <div className="truncate text-xs">
                        <div className="font-semibold text-slate-900 truncate">{doc.original_filename}</div>
                        <div className="text-[11px] text-slate-500 flex items-center gap-2 mt-0.5">
                          <span className="capitalize font-medium text-brand-700">{doc.document_type.replace('_', ' ')}</span>
                          <span>•</span>
                          <span>{(doc.file_size / 1024).toFixed(0)} KB</span>
                          {doc.is_ocr_applied && (
                            <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">OCR</span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[11px] text-slate-400 bg-white px-2 py-1 rounded border border-slate-200">
                        {doc.extracted_fields?.length || 0} fields
                      </span>
                      <button
                        onClick={() => handleDeleteDoc(doc.id)}
                        className="p-1.5 text-slate-400 hover:text-rose-500 rounded"
                        title="Delete Document"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Structured Fields Table */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Extracted Structured Entities (Agent 1 Output)</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                    <th className="py-2.5 px-3">Field Name</th>
                    <th className="py-2.5 px-3">Extracted Entity Value</th>
                    <th className="py-2.5 px-3">Confidence</th>
                    <th className="py-2.5 px-3">Source Page</th>
                    <th className="py-2.5 px-3">Method</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {documents.flatMap(d => d.extracted_fields || []).length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-6 text-center text-slate-400">
                        No structured fields extracted yet. Run the AI Investigation pipeline to extract entities.
                      </td>
                    </tr>
                  ) : (
                    documents.flatMap(d => d.extracted_fields || []).map((f) => (
                      <tr key={f.id} className="hover:bg-slate-50/60">
                        <td className="py-2.5 px-3 font-semibold text-slate-700 capitalize">
                          {f.field_name.replace(/_/g, ' ')}
                        </td>
                        <td className="py-2.5 px-3 font-mono text-slate-900 font-medium">
                          {f.field_value || 'null'}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded font-semibold text-[11px]">
                            {(f.confidence * 100).toFixed(0)}%
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-500 font-medium">
                          Page {f.page_number}
                        </td>
                        <td className="py-2.5 px-3 text-[11px] text-slate-400 uppercase">
                          {f.extraction_method}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: 5-AGENT PIPELINE PROGRESS & STATUS */}
      {activeTab === 'investigation' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900">LangGraph 5-Agent Multi-Agent Pipeline</h2>
              <p className="text-xs text-slate-500">Stateful, parallel multi-agent graph with isolated failure domains</p>
            </div>
            <button
              onClick={handleTriggerInvestigation}
              disabled={investigating}
              className="px-4 py-2 bg-brand-600 hover:bg-brand-500 text-white rounded-lg text-xs font-semibold shadow-sm transition-colors"
            >
              {investigating ? 'Running Pipeline...' : 'Re-run Investigation Pipeline'}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-3 text-xs">
            {[
              { num: 1, name: "Document Extractor", desc: "PyMuPDF & Tesseract OCR fallback", color: "border-brand-500 bg-brand-50/40 text-brand-800" },
              { num: 2, name: "Policy Validator", desc: "RAG FAISS & Page Citations", color: "border-emerald-500 bg-emerald-50/40 text-emerald-800" },
              { num: 3, name: "Evidence Verifier", desc: "Cross-Doc Match & Duplicates", color: "border-amber-500 bg-amber-50/40 text-amber-800" },
              { num: 4, name: "Risk Assessor", desc: "0-100 Scoring & ML Isolation Forest", color: "border-rose-500 bg-rose-50/40 text-rose-800" },
              { num: 5, name: "Report Synthesizer", desc: "Executive Dossier & Recommendations", color: "border-purple-500 bg-purple-50/40 text-purple-800" },
            ].map((ag) => (
              <div key={ag.num} className={`p-4 rounded-xl border-2 ${ag.color} flex flex-col justify-between space-y-2`}>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-white border">Agent {ag.num}</span>
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  </div>
                  <h3 className="font-bold text-xs">{ag.name}</h3>
                  <p className="text-[11px] opacity-80 mt-1">{ag.desc}</p>
                </div>
                <div className="pt-2 text-[10px] font-mono opacity-70 border-t border-slate-200/50">
                  Status: Completed
                </div>
              </div>
            ))}
          </div>

          <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs space-y-2">
            <h4 className="font-bold text-slate-800">State Transition Log:</h4>
            <p className="text-slate-600 font-mono text-[11px]">
              START ➔ Document Extraction Node ➔ [Fork] Parallel Policy RAG & Evidence Verification ➔ [Join] Risk Assessment & ML Anomaly ➔ Investigation Report Node ➔ [HITL Pause: review_required] ➔ Awaiting Officer Review.
            </p>
          </div>
        </div>
      )}

      {/* TAB 4: HYBRID ANOMALY DETECTION (RULE-BASED + ML ISOLATION FOREST) */}
      {activeTab === 'anomaly' && (
        <div className="space-y-6">
          {/* Top Combined Summary */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <Zap className="w-5 h-5 text-amber-500" /> Hybrid Anomaly Detection Dashboard
                </h2>
                <p className="text-xs text-slate-500">Combining deterministic business rules with scikit-learn Isolation Forest unsupervised detection</p>
              </div>

              <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                anomalyAnalysis?.ml_anomaly_detection.is_anomaly
                  ? 'bg-amber-100 text-amber-800 border border-amber-300'
                  : 'bg-emerald-100 text-emerald-800 border border-emerald-300'
              }`}>
                {anomalyAnalysis?.ml_anomaly_detection.is_anomaly ? 'Statistical Anomaly Flagged' : 'Within Normal Claim Bounds'}
              </span>
            </div>

            <div className="p-3.5 bg-slate-50 rounded-lg border border-slate-200 text-xs text-slate-700 leading-relaxed">
              <strong>Combined Synthesis:</strong> {anomalyAnalysis?.combined_assessment || 'Run investigation to assess anomalies.'}
            </div>
          </div>

          {/* Side-by-side: Rule-Based vs Machine Learning */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Left: Rule-Based Anomaly Results */}
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
              <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-brand-600" /> A. Deterministic Rule-Based Findings ({findings.length})
              </h3>

              {findings.length === 0 ? (
                <div className="text-center py-8 text-slate-400 text-xs">
                  No rule-based discrepancies or duplicate invoice flags detected.
                </div>
              ) : (
                <div className="space-y-3">
                  {findings.map((f) => (
                    <div key={f.id} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50 text-xs space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900">{f.title || f.field}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          f.severity === 'high' ? 'bg-rose-100 text-rose-800' :
                          f.severity === 'medium' ? 'bg-amber-100 text-amber-800' : 'bg-slate-200 text-slate-700'
                        }`}>
                          {f.severity}
                        </span>
                      </div>
                      <p className="text-slate-600 leading-relaxed">{f.explanation}</p>
                      {f.expected_value && (
                        <div className="font-mono text-[11px] text-slate-500 bg-white p-2 rounded border border-slate-100">
                          <div>Expected: {f.expected_value}</div>
                          <div>Observed: {f.found_value}</div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Right: Machine Learning (Isolation Forest) Results */}
            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
              <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-500" /> B. Machine Learning Anomaly Detector (Isolation Forest)
              </h3>

              <div className="p-4 bg-amber-50/60 rounded-xl border border-amber-200 space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-amber-950">Normalized Anomaly Score:</span>
                  <span className="font-mono font-bold text-amber-900 text-sm">
                    {anomalyAnalysis?.ml_anomaly_detection?.anomaly_score !== undefined
                      ? `${(anomalyAnalysis.ml_anomaly_detection.anomaly_score * 100).toFixed(1)}%`
                      : 'N/A'}
                  </span>
                </div>
                <div className="w-full bg-amber-200 rounded-full h-2.5">
                  <div 
                    className="h-2.5 rounded-full bg-amber-600 transition-all"
                    style={{ width: `${(anomalyAnalysis?.ml_anomaly_detection?.anomaly_score || 0) * 100}%` }}
                  />
                </div>
                <div className="text-[11px] text-amber-800 flex justify-between">
                  <span>0.0 (Standard Claim Profile)</span>
                  <span>1.0 (Extreme Statistical Outlier)</span>
                </div>
              </div>

              {/* Contributing Features Table */}
              <div className="text-xs space-y-2">
                <span className="font-semibold text-slate-800 block">Outlier Feature Deviations (z-score ≥ 1.75σ):</span>
                {(!anomalyAnalysis?.ml_anomaly_detection?.contributing_features || 
                  anomalyAnalysis.ml_anomaly_detection.contributing_features.length === 0) ? (
                  <p className="text-slate-400 italic">All evaluated numerical features fall within standard historical standard deviation bands.</p>
                ) : (
                  <div className="space-y-2">
                    {anomalyAnalysis.ml_anomaly_detection.contributing_features.map((feat, i) => (
                      <div key={i} className="p-2.5 rounded bg-slate-50 border border-slate-200 text-[11px] space-y-0.5">
                        <div className="flex justify-between font-semibold text-slate-800">
                          <span className="capitalize">{feat.feature.replace(/_/g, ' ')}</span>
                          <span className="font-mono text-amber-700">Value: {feat.value} (z = {feat.z_score})</span>
                        </div>
                        <p className="text-slate-600">{feat.interpretation}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Model Disclaimer */}
              <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-[11px] text-slate-500 leading-relaxed">
                <strong>Model Governance & Limitations:</strong> {anomalyAnalysis?.limitations_disclaimer || (
                  "Isolation Forest evaluates multivariate statistical outlier density against historical distributions. An anomaly indicator signifies statistical atypicality and is never an accusation of fraud."
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: EXPLAINABLE RISK ASSESSMENT */}
      {activeTab === 'risk' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <ShieldAlert className="w-5 h-5 text-rose-500" /> Explainable Risk Assessment (0–100 Scale)
              </h2>
              <p className="text-xs text-slate-500">
                Transparent factor breakdown. Functions strictly as an <strong>investigation-priority indicator</strong>, not fraud probability.
              </p>
            </div>

            <div className="flex items-center gap-3">
              <div className="text-right">
                <div className="text-[10px] uppercase font-bold text-slate-400">Calculated Score</div>
                <div className="font-mono text-2xl font-black text-slate-900">
                  {riskAssessment?.risk_score || claim.risk_score || 0}/100
                </div>
              </div>
              <span className={`px-3 py-1.5 rounded-lg text-xs font-bold uppercase ${
                (riskAssessment?.risk_category || claim.risk_category) === 'high' ? 'bg-rose-100 text-rose-800 border border-rose-200' :
                (riskAssessment?.risk_category || claim.risk_category) === 'medium' ? 'bg-amber-100 text-amber-800 border border-amber-200' :
                'bg-emerald-100 text-emerald-800 border border-emerald-200'
              }`}>
                {riskAssessment?.risk_category || claim.risk_category || 'low'} Risk
              </span>
            </div>
          </div>

          {/* Factor Breakdown Table */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Itemized Risk Point Ledger</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                    <th className="py-2.5 px-3">Evaluated Risk Factor / Rule</th>
                    <th className="py-2.5 px-3">Points Assessed</th>
                    <th className="py-2.5 px-3">Severity</th>
                    <th className="py-2.5 px-3">Documentary Rationale</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(!riskAssessment?.factor_breakdown || riskAssessment.factor_breakdown.length === 0) ? (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-slate-400">
                        No risk factors flagged. Standard routine claim.
                      </td>
                    </tr>
                  ) : (
                    riskAssessment.factor_breakdown.map((f, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/60">
                        <td className="py-2.5 px-3 font-semibold text-slate-800">{f.rule}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-rose-600">+{f.points} pts</td>
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            f.severity === 'high' ? 'bg-rose-100 text-rose-800' :
                            f.severity === 'medium' ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-600'
                          }`}>
                            {f.severity}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-600">{f.reason}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Explanation Callout */}
          <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 text-xs space-y-1.5">
            <span className="font-bold text-slate-900 block">Agent 4 Natural Language Synthesis:</span>
            <p className="text-slate-700 leading-relaxed">
              {riskAssessment?.explanation || 'Risk assessment synthesis will be generated once investigation is run.'}
            </p>
          </div>
        </div>
      )}

      {/* TAB 6: EVIDENCE TRACEABILITY & DATA LINEAGE */}
      {activeTab === 'lineage' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <GitBranch className="w-5 h-5 text-indigo-600" /> Evidence Traceability & Data Lineage Graph
            </h2>
            <p className="text-xs text-slate-500">Every finding is traceable to its source document, page number, agent rule, and human decision</p>
          </div>

          {/* Visual Lineage Nodes */}
          <div className="p-4 bg-indigo-50/40 rounded-xl border border-indigo-100 space-y-3">
            <h3 className="text-xs font-bold text-indigo-900">End-to-End Decision Lineage:</h3>
            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-700">
              <span className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 shadow-xs">
                📄 Claim #{claim.claim_number}
              </span>
              <ArrowRight className="w-4 h-4 text-indigo-400" />
              <span className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 shadow-xs">
                📂 {documents.length} Uploaded Docs
              </span>
              <ArrowRight className="w-4 h-4 text-indigo-400" />
              <span className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 shadow-xs">
                🔍 {findings.length} Agent Findings
              </span>
              <ArrowRight className="w-4 h-4 text-indigo-400" />
              <span className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 shadow-xs">
                ⚖️ Risk Score ({claim.risk_score || 0}/100)
              </span>
              <ArrowRight className="w-4 h-4 text-indigo-400" />
              <span className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white shadow-xs">
                👤 Human Adjudication
              </span>
            </div>
          </div>

          {/* Traceability Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                  <th className="py-2.5 px-3">Finding Title</th>
                  <th className="py-2.5 px-3">Responsible Agent / Rule</th>
                  <th className="py-2.5 px-3">Source Document(s) & Page Citations</th>
                  <th className="py-2.5 px-3">Verification Lineage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {findings.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-6 text-center text-slate-400">
                      No findings requiring traceability. All evidence records consistent.
                    </td>
                  </tr>
                ) : (
                  findings.map((f) => (
                    <tr key={f.id} className="hover:bg-slate-50/60">
                      <td className="py-3 px-3 font-semibold text-slate-800">{f.title || f.field}</td>
                      <td className="py-3 px-3 text-slate-600">{f.agent_name}</td>
                      <td className="py-3 px-3">
                        {f.evidence_docs && f.evidence_docs.length > 0 ? (
                          <div className="space-y-1">
                            {f.evidence_docs.map((ed, i) => (
                              <div key={i} className="font-mono text-[11px] text-brand-700 bg-brand-50/60 p-1 rounded inline-block mr-2">
                                📎 {ed.document} (Page {ed.page}) {ed.excerpt ? `— "${ed.excerpt}"` : ''}
                              </div>
                            ))}
                          </div>
                        ) : (
                          <span className="text-slate-400 italic">Page reference could not be established</span>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          f.status === 'inconsistent' ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-600'
                        }`}>
                          {f.status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 7: INVESTIGATION REPORT DOSSIER */}
      {activeTab === 'report' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <FileText className="w-5 h-5 text-brand-600" /> Formal Claims Investigation Dossier
              </h2>
              <p className="text-xs text-slate-500">Synthesized report prepared by Agent 5 for claims adjuster review</p>
            </div>
            <button
              onClick={() => window.print()}
              className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold"
            >
              Print / Export PDF
            </button>
          </div>

          {report ? (
            <div className="space-y-4 text-xs">
              <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <span className="font-bold text-slate-900 text-sm">Executive Summary:</span>
                <p className="text-slate-700 leading-relaxed">{report.executive_summary}</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                  <span className="font-bold text-slate-900">Policy Coverage Adjudication:</span>
                  <p className="text-slate-700 leading-relaxed">{report.policy_verdict}</p>
                </div>
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                  <span className="font-bold text-slate-900">Cross-Document Evidence Verdict:</span>
                  <p className="text-slate-700 leading-relaxed">{report.evidence_verdict}</p>
                </div>
              </div>

              <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
                <span className="font-bold text-slate-900">Risk Assessment Verdict:</span>
                <p className="text-slate-700 leading-relaxed">{report.risk_verdict}</p>
              </div>

              <div className="p-4 bg-brand-50/60 rounded-lg border border-brand-200 text-brand-950 flex items-center justify-between">
                <div>
                  <span className="font-bold block">Recommended Next Action:</span>
                  <span className="text-sm font-black uppercase text-brand-800">
                    {report.recommended_action.replace(/_/g, ' ')}
                  </span>
                </div>
                <button
                  onClick={() => setActiveTab('review')}
                  className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-lg text-xs shadow-sm"
                >
                  Proceed to Adjudication →
                </button>
              </div>
            </div>
          ) : (
            <div className="text-center py-10 text-slate-400 text-xs">
              No investigation dossier compiled yet. Click "Run 5-Agent Investigation" to formulate report.
            </div>
          )}
        </div>
      )}

      {/* TAB 8: HUMAN REVIEW & ADJUDICATION */}
      {activeTab === 'review' && (
        <div className="space-y-6">
          {/* Finding Acceptance/Dispute Section */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-emerald-600" /> 1. Review & Adjudicate Agent Findings ({findings.length})
            </h2>
            <p className="text-xs text-slate-500">Investigators can accept, dispute, or resolve specific agent observations before making a final claim decision.</p>

            {findings.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No contentious findings flagged by agents.</p>
            ) : (
              <div className="space-y-3">
                {findings.map((f) => (
                  <div key={f.id} className="p-4 rounded-lg border border-slate-200 bg-slate-50/50 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-xs">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900">{f.title || f.field}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                          f.is_disputed ? 'bg-rose-100 text-rose-800' :
                          f.is_resolved ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'
                        }`}>
                          {f.is_disputed ? 'DISPUTED' : f.is_resolved ? 'RESOLVED' : 'PENDING'}
                        </span>
                      </div>
                      <p className="text-slate-600">{f.explanation}</p>
                      {f.dispute_reason && (
                        <p className="text-rose-700 font-medium">Dispute Note: {f.dispute_reason}</p>
                      )}
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => handleFindingAction(f.id, 'accept')}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 hover:bg-slate-100 text-slate-700 rounded text-xs font-semibold transition-colors flex items-center gap-1"
                      >
                        <Check className="w-3 h-3 text-emerald-600" /> Accept
                      </button>
                      <button
                        onClick={() => handleFindingAction(f.id, 'dispute')}
                        className="px-2.5 py-1.5 bg-white border border-slate-200 hover:bg-slate-100 text-rose-700 rounded text-xs font-semibold transition-colors flex items-center gap-1"
                      >
                        <X className="w-3 h-3 text-rose-600" /> Dispute
                      </button>
                      <button
                        onClick={() => handleFindingAction(f.id, 'resolve')}
                        className="px-2.5 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 rounded text-xs font-semibold transition-colors"
                      >
                        Mark Resolved
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Binding Human Decision Form */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-5">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-brand-600" /> 2. Authorized Human Review Adjudication
            </h2>
            <p className="text-xs text-slate-500">
              In strict adherence to ClaimGuard AI governance, an AI-generated score alone will never automatically reject or approve a claim.
              Authorized officers retain final decision authority.
            </p>

            {reviewSuccessMsg && (
              <div className="p-3.5 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-lg flex items-center gap-2 font-medium">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>{reviewSuccessMsg}</span>
              </div>
            )}

            <form onSubmit={handleSubmitReviewDecision} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Adjudication Action *</label>
                  <select
                    value={reviewDecision}
                    onChange={(e) => setReviewDecision(e.target.value)}
                    className="w-full py-2 px-3 border border-slate-300 rounded-lg bg-white font-semibold text-slate-800"
                  >
                    <option value="approved">Approve Claim for Settlement</option>
                    <option value="request_info">Request Additional Documents</option>
                    <option value="escalate">Escalate to Senior SIU Investigator</option>
                    <option value="rejected">Reject Claim Under Policy Terms</option>
                  </select>
                </div>

                <div>
                  <label className="block font-medium text-slate-700 mb-1">Approved Settlement Amount (INR)</label>
                  <input
                    type="number"
                    value={approvedAmount}
                    onChange={(e) => setApprovedAmount(Number(e.target.value) || '')}
                    className="w-full py-2 px-3 border border-slate-300 rounded-lg font-mono font-bold"
                  />
                </div>
              </div>

              <div>
                <label className="block font-medium text-slate-700 mb-1">Officer Justification & Audit Notes *</label>
                <textarea
                  required
                  rows={3}
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Record adjuster review rationale, surveyor verification notes, or policy exclusion citations..."
                  className="w-full p-3 border border-slate-300 rounded-lg"
                />
              </div>

              <div className="flex justify-end pt-2">
                <button
                  type="submit"
                  disabled={submittingReview}
                  className="px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-lg shadow-sm transition-colors disabled:opacity-50"
                >
                  {submittingReview ? 'Recording Decision...' : 'Commit Binding Adjudication Decision →'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* TAB 9: AUDIT LEDGER */}
      {activeTab === 'audit' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <History className="w-5 h-5 text-slate-600" /> Immutable Compliance Audit Trail
          </h2>
          <p className="text-xs text-slate-500">Forensic, tamper-evident transaction ledger recording every mutation, agent execution, and human decision</p>

          <div className="divide-y divide-slate-100 text-xs">
            {auditLogs.length === 0 ? (
              <div className="text-center py-8 text-slate-400">No audit events recorded.</div>
            ) : (
              auditLogs.map((log) => (
                <div key={log.id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-slate-800">{log.action}</span>
                      <span className="text-[10px] font-mono text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded">
                        {log.entity_type} #{log.entity_id || ''}
                      </span>
                    </div>
                    <pre className="text-[11px] font-mono text-slate-600 bg-slate-50 p-2 rounded border border-slate-100 max-w-xl overflow-x-auto">
                      {JSON.stringify(log.details, null, 2)}
                    </pre>
                  </div>
                  <div className="text-right text-[11px] text-slate-400 shrink-0">
                    <div>{new Date(log.timestamp || log.created_at || Date.now()).toLocaleString()}</div>
                    <div className="font-medium text-slate-600">{log.user_name || log.user_email || 'System'}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};
