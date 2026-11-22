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
  Phone,
  Mail,
  MapPin,
  Clock,
  Calendar,
  Users,
  DollarSign,
  Activity,
  Layers,
  ArrowRight,
  ArrowLeft,
  Check,
  X,
  FileCheck,
  Sparkles,
  Info,
  Download
} from 'lucide-react';
import { 
  claimsService, 
  documentsService, 
  investigationService, 
  reviewService,
  auditService 
} from '../../services/api';
import { 
  Claim, 
  DocumentDetail, 
  AgentFinding, 
  RiskAssessment, 
  InvestigationReport,
  ClaimComplexity,
  AnomalyAnalysis,
  AuditLogItem 
} from '../../types';

export const EmployeeClaimDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [documents, setDocuments] = useState<DocumentDetail[]>([]);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [complexity, setComplexity] = useState<ClaimComplexity | null>(null);
  const [anomalyAnalysis, setAnomalyAnalysis] = useState<AnomalyAnalysis | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);

  // 4 Primary Enterprise Tabs
  const [activeTab, setActiveTab] = useState<'overview' | 'documents' | 'findings' | 'audit'>('overview');

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [docType, setDocType] = useState('other');
  const [actionLoading, setActionLoading] = useState<number | null>(null);

  const loadClaimData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, docsData, findingsData, repData, compData, anomData, logsData] = await Promise.all([
        claimsService.getById(id),
        documentsService.list(id).catch(() => []),
        investigationService.getFindings(id).catch(() => []),
        investigationService.getReport(id).catch(() => null),
        claimsService.getComplexity(id).catch(() => null),
        claimsService.getAnomalyAnalysis(id).catch(() => null),
        auditService.getLogs(id).catch(() => [])
      ]);

      setClaim(claimData);
      setDocuments(docsData);
      setFindings(findingsData);
      setReport(repData);
      setComplexity(compData);
      setAnomalyAnalysis(anomData);
      setAuditLogs(logsData);

      if (claimData.risk_score !== undefined && claimData.risk_score !== null) {
        try {
          const ra = await investigationService.getRiskAssessment(id);
          setRiskAssessment(ra);
        } catch {}
      }
    } catch (e) {
      console.error('Failed to load employee claim details:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadClaimData();
  }, [id]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!id || !e.target.files || e.target.files.length === 0) return;
    try {
      setUploading(true);
      const files = Array.from(e.target.files);
      await documentsService.upload(id, files, docType);
      await loadClaimData();
    } catch (err: any) {
      alert('Upload failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  const handleResolveFinding = async (findingId: number) => {
    if (!id) return;
    try {
      setActionLoading(findingId);
      await reviewService.resolveFinding(id, findingId, "Verified by claims officer in workbench");
      await loadClaimData();
    } catch (err) {
      console.error('Error resolving finding:', err);
    } finally {
      setActionLoading(null);
    }
  };

  const handleDisputeFinding = async (findingId: number) => {
    if (!id) return;
    const reason = window.prompt("Enter dispute reason or justification for overriding AI finding:");
    if (!reason) return;
    try {
      setActionLoading(findingId);
      await reviewService.disputeFinding(id, findingId, reason);
      await loadClaimData();
    } catch (err) {
      console.error('Error disputing finding:', err);
    } finally {
      setActionLoading(null);
    }
  };

  const handleDownloadPdf = async () => {
    if (!id || !claim) return;
    try {
      setDownloadingPdf(true);
      await investigationService.downloadPdf(id, claim.claim_number);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to download PDF report. Ensure investigation is complete.');
    } finally {
      setDownloadingPdf(false);
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm font-mono">Loading Claim Detail Workbench...</p>
      </div>
    );
  }

  if (!claim) {
    return <div className="p-8 text-center text-slate-500">Claim record not found.</div>;
  }

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb & Action Banner */}
      <div>
        <Link
          to="/employee/claims"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 mb-3"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Claims Management
        </Link>

        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <span className="font-mono text-xl font-extrabold text-brand-700 bg-brand-50 px-3 py-1 rounded-lg border border-brand-200">
                {claim.claim_number}
              </span>
              <span className="px-2.5 py-1 rounded-full text-xs font-semibold capitalize bg-slate-100 text-slate-800">
                {claim.category} Insurance
              </span>
              <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-800">
                {claim.status.replace('_', ' ').toUpperCase()}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-2">
              Policyholder: <span className="font-semibold text-slate-800">{claim.customer_name}</span> &bull; Policy #{claim.policy_number} &bull; Registered on {new Date(claim.created_at).toLocaleString()}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={handleDownloadPdf}
              disabled={downloadingPdf || !report}
              className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold text-xs shadow-sm disabled:opacity-40 transition-all"
              title={!report ? "Run AI investigation first to generate report" : "Download PDF report"}
            >
              {downloadingPdf ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Generating PDF...</span>
                </>
              ) : (
                <>
                  <Download className="w-3.5 h-3.5 text-blue-400" />
                  <span>Download Report (PDF)</span>
                </>
              )}
            </button>
            <Link
              to={`/employee/investigation?claimId=${claim.id}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-semibold text-xs shadow-sm transition-all"
            >
              <Bot className="w-4 h-4" /> AI Investigation Dossier
            </Link>
            <Link
              to={`/employee/review-audit?claimId=${claim.id}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-xs shadow-sm transition-all"
            >
              <UserCheck className="w-4 h-4" /> Adjudicate Claim
            </Link>
          </div>
        </div>
      </div>

      {/* 4 Distinct Enterprise Tabs Navigation */}
      <div className="flex border-b border-slate-200 bg-white rounded-t-xl px-4 pt-2 gap-2 text-xs font-semibold">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-3 border-b-2 flex items-center gap-2 transition-all ${
            activeTab === 'overview'
              ? 'border-brand-600 text-brand-700 font-bold'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <FileText className="w-4 h-4" /> Tab 1: Overview & FNOL Data
        </button>

        <button
          onClick={() => setActiveTab('documents')}
          className={`px-4 py-3 border-b-2 flex items-center gap-2 transition-all ${
            activeTab === 'documents'
              ? 'border-brand-600 text-brand-700 font-bold'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <UploadCloud className="w-4 h-4" /> Tab 2: Supporting Documents & Extracted Evidence ({documents.length})
        </button>

        <button
          onClick={() => setActiveTab('findings')}
          className={`px-4 py-3 border-b-2 flex items-center gap-2 transition-all ${
            activeTab === 'findings'
              ? 'border-brand-600 text-brand-700 font-bold'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Bot className="w-4 h-4" /> Tab 3: AI Findings & Discrepancies ({findings.length})
        </button>

        <button
          onClick={() => setActiveTab('audit')}
          className={`px-4 py-3 border-b-2 flex items-center gap-2 transition-all ${
            activeTab === 'audit'
              ? 'border-brand-600 text-brand-700 font-bold'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <History className="w-4 h-4" /> Tab 4: Review History & Audit Trail ({auditLogs.length})
        </button>
      </div>

      {/* TAB 1: Overview & FNOL Data */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="bg-white rounded-b-xl rounded-tr-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3 mb-4">
              FNOL Telemetric Intake & Incident Scope
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 text-xs">
              <div>
                <span className="text-slate-400 block font-medium">Customer Full Name:</span>
                <span className="font-bold text-slate-800 text-sm">{claim.customer_name}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Policy ID / Number:</span>
                <span className="font-mono font-bold text-slate-800 text-sm">{claim.policy_number}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Claim Category:</span>
                <span className="font-semibold text-slate-800 capitalize flex items-center gap-1.5 mt-0.5">
                  {claim.category === 'motor' ? <Car className="w-4 h-4 text-blue-500" /> : <Home className="w-4 h-4 text-purple-500" />}
                  {claim.category} Insurance
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Contact Phone:</span>
                <span className="font-semibold text-slate-800">{claim.contact_phone || 'N/A'}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Contact Email:</span>
                <span className="font-semibold text-slate-800">{claim.contact_email || 'N/A'}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Incident Date & Time:</span>
                <span className="font-semibold text-slate-800">{claim.incident_date} {claim.incident_time || ''}</span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-400 block font-medium">Incident Location:</span>
                <span className="font-semibold text-slate-800 flex items-center gap-1.5 mt-0.5">
                  <MapPin className="w-4 h-4 text-slate-400 shrink-0" />
                  {claim.incident_location || 'Not recorded'}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Third Party Involved:</span>
                <span className={`font-bold ${claim.third_party_involved ? 'text-rose-600' : 'text-slate-700'}`}>
                  {claim.third_party_involved ? 'Yes - Third Party Claim' : 'No - Single Party'}
                </span>
              </div>

              <div className="sm:col-span-3">
                <span className="text-slate-400 block font-medium">Incident Narrative / Loss Description:</span>
                <p className="mt-1 p-3.5 bg-slate-50 rounded-lg text-slate-700 border border-slate-200 leading-relaxed font-sans">
                  {claim.incident_description}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block font-medium">Estimated Damage Amount:</span>
                <span className="text-lg font-bold text-slate-900 mt-1 block">
                  ₹{Number(claim.estimated_damage_amount || claim.claim_amount).toLocaleString()}
                </span>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block font-medium">Claim Amount Requested:</span>
                <span className="text-lg font-bold text-slate-900 mt-1 block">
                  ₹{Number(claim.claim_amount).toLocaleString()}
                </span>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <span className="text-slate-500 block font-medium">Complexity Classification:</span>
                <span className="text-sm font-bold uppercase mt-1 block text-brand-700">
                  {claim.complexity_level || 'Low'} Complexity
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: Supporting Documents & Extracted Evidence */}
      {activeTab === 'documents' && (
        <div className="space-y-6">
          <div className="bg-white rounded-b-xl rounded-tr-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-4 mb-6">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Document Corpus & OCR Extraction Details</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  OCR-processed documents with extracted entity key-value pairs and confidence scores.
                </p>
              </div>

              {/* Upload form for officer */}
              <div className="flex items-center gap-2">
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 focus:outline-none"
                >
                  <option value="other">General Document</option>
                  <option value="repair_invoice">Repair Invoice</option>
                  <option value="repair_estimate">Workshop Estimate</option>
                  <option value="rc_book">Registration (RC)</option>
                  <option value="driving_license">Driver's License</option>
                  <option value="incident_photos">Scene Photos</option>
                  <option value="fir_report">Police FIR</option>
                </select>

                <label className="px-3.5 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-semibold text-xs cursor-pointer shadow-sm transition-colors flex items-center gap-1.5">
                  <UploadCloud className="w-3.5 h-3.5" />
                  <span>{uploading ? 'Uploading...' : 'Upload Evidence'}</span>
                  <input
                    type="file"
                    multiple
                    disabled={uploading}
                    onChange={handleFileUpload}
                    className="hidden"
                    accept=".pdf,.png,.jpg,.jpeg,.tiff"
                  />
                </label>
              </div>
            </div>

            {documents.length === 0 ? (
              <div className="py-12 text-center text-slate-400 text-xs">
                No supporting documents attached to this claim.
              </div>
            ) : (
              <div className="space-y-6">
                {documents.map((doc) => (
                  <div key={doc.id} className="rounded-xl border border-slate-200 overflow-hidden">
                    <div className="p-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <FileText className="w-5 h-5 text-brand-600" />
                        <div>
                          <span className="font-bold text-xs text-slate-900">{doc.original_filename}</span>
                          <span className="text-[11px] text-slate-500 ml-2">
                            ({(doc.file_size / 1024).toFixed(1)} KB &bull; Type: <span className="font-semibold capitalize">{doc.document_type.replace('_', ' ')}</span>)
                          </span>
                        </div>
                      </div>

                      <span className="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase bg-emerald-100 text-emerald-800">
                        OCR Processed
                      </span>
                    </div>

                    {/* Extracted Fields from this document */}
                    <div className="p-4 bg-white">
                      <h4 className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-2">
                        Extracted Key-Value Entities
                      </h4>
                      {doc.extracted_fields && doc.extracted_fields.length > 0 ? (
                        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                          {doc.extracted_fields.map((f, idx) => (
                            <div key={idx} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                              <span className="text-slate-400 block text-[10px] uppercase font-semibold font-mono">
                                {f.field_name}
                              </span>
                              <span className="font-bold text-slate-800 text-xs mt-0.5 block truncate">
                                {f.field_value || 'N/A'}
                              </span>
                              <div className="flex justify-between items-center text-[10px] text-slate-400 mt-1 pt-1 border-t border-slate-200/50">
                                <span>Conf: {(f.confidence * 100).toFixed(0)}%</span>
                                <span>Page {f.page_number}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-400 italic">No structured fields extracted from this document file.</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: AI Findings & Discrepancies */}
      {activeTab === 'findings' && (
        <div className="space-y-6">
          <div className="bg-white rounded-b-xl rounded-tr-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4 mb-6">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Multi-Agent Verification Findings</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Cross-document discrepancies, policy coverage checks, and fraud indicators flagged by LangGraph agents.
                </p>
              </div>

              <Link
                to={`/employee/investigation?claimId=${claim.id}`}
                className="px-3.5 py-1.5 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold text-xs flex items-center gap-1.5 transition-colors"
              >
                <Bot className="w-3.5 h-3.5" /> Open Full AI Dossier
              </Link>
            </div>

            {findings.length === 0 ? (
              <div className="py-12 text-center text-slate-400 text-xs">
                No findings generated. Run the Multi-Agent AI Investigation pipeline to analyze this claim.
              </div>
            ) : (
              <div className="space-y-4">
                {findings.map((finding) => (
                  <div
                    key={finding.id}
                    className={`p-4 rounded-xl border text-xs ${
                      finding.severity === 'high'
                        ? 'border-rose-200 bg-rose-50/40'
                        : finding.severity === 'medium'
                        ? 'border-amber-200 bg-amber-50/40'
                        : 'border-slate-200 bg-slate-50/40'
                    }`}
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 border-b border-slate-200/60 mb-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            finding.severity === 'high'
                              ? 'bg-rose-100 text-rose-800'
                              : finding.severity === 'medium'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-slate-100 text-slate-800'
                          }`}
                        >
                          {finding.severity} Severity
                        </span>
                        <span className="font-bold text-slate-900 font-sans text-xs">
                          {finding.title || finding.field}
                        </span>
                      </div>

                      <div className="flex items-center gap-2">
                        {finding.is_resolved ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                            Officer Resolved
                          </span>
                        ) : finding.is_disputed ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                            Finding Disputed
                          </span>
                        ) : (
                          <div className="flex items-center gap-1.5">
                            <button
                              onClick={() => handleResolveFinding(finding.id)}
                              disabled={actionLoading === finding.id}
                              className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-[11px] flex items-center gap-1 transition-colors"
                            >
                              <Check className="w-3 h-3" /> Accept Finding
                            </button>
                            <button
                              onClick={() => handleDisputeFinding(finding.id)}
                              disabled={actionLoading === finding.id}
                              className="px-2.5 py-1 rounded bg-slate-200 hover:bg-slate-300 text-slate-700 font-semibold text-[11px] flex items-center gap-1 transition-colors"
                            >
                              <X className="w-3 h-3" /> Dispute
                            </button>
                          </div>
                        )}
                      </div>
                    </div>

                    <p className="text-slate-700 leading-relaxed font-sans">{finding.explanation}</p>

                    {(finding.expected_value || finding.found_value) && (
                      <div className="mt-2.5 p-2 rounded-lg bg-white/80 border border-slate-200/80 grid grid-cols-2 gap-2 font-mono text-[11px]">
                        <div>
                          <span className="text-slate-400 block font-sans text-[10px]">Expected:</span>
                          <span className="text-slate-700">{finding.expected_value || 'None'}</span>
                        </div>
                        <div>
                          <span className="text-slate-400 block font-sans text-[10px]">Found in Evidence:</span>
                          <span className="text-rose-700 font-bold">{finding.found_value || 'None'}</span>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: Review History & Audit Trail */}
      {activeTab === 'audit' && (
        <div className="space-y-6">
          <div className="bg-white rounded-b-xl rounded-tr-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3 mb-4">
              Immutable Audit Ledger & Human Decision History
            </h2>

            {auditLogs.length === 0 ? (
              <div className="py-12 text-center text-slate-400 text-xs">
                No audit entries recorded for this claim.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
                    <tr>
                      <th className="px-4 py-3">Timestamp</th>
                      <th className="px-4 py-3">User / Actor</th>
                      <th className="px-4 py-3">Action</th>
                      <th className="px-4 py-3">Entity Type</th>
                      <th className="px-4 py-3">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-slate-700 font-mono text-[11px]">
                    {auditLogs.map((log) => (
                      <tr key={log.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                          {new Date(log.created_at || log.timestamp || Date.now()).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 font-sans font-semibold text-slate-900">
                          {log.user_name || 'System / AI'}
                        </td>
                        <td className="px-4 py-3 font-bold text-brand-700">
                          {log.action}
                        </td>
                        <td className="px-4 py-3 text-slate-600">
                          {log.entity_type}
                        </td>
                        <td className="px-4 py-3 text-slate-600 max-w-xs truncate" title={JSON.stringify(log.details)}>
                          {JSON.stringify(log.details)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
