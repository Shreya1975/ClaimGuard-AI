import React, { useEffect, useState } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { 
  Bot, 
  FileText, 
  ShieldCheck, 
  ShieldAlert, 
  AlertTriangle, 
  CheckCircle2, 
  Search, 
  Clock, 
  RefreshCw, 
  ArrowRight,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  FileCheck,
  Building,
  Car,
  Home,
  Cpu,
  Zap,
  Layers,
  Activity,
  Check,
  X,
  FileCode,
  Shield,
  Download
} from 'lucide-react';
import { 
  claimsService, 
  investigationService, 
  reviewService 
} from '../../services/api';
import { 
  Claim, 
  AgentFinding, 
  RiskAssessment, 
  InvestigationReport, 
  AgentRun,
  ClaimComplexity 
} from '../../types';

export const EmployeeInvestigation: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const claimIdParam = searchParams.get('claimId');

  const [allClaims, setAllClaims] = useState<Claim[]>([]);
  const [selectedClaimId, setSelectedClaimId] = useState<string>(claimIdParam || '');
  const [claim, setClaim] = useState<Claim | null>(null);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [complexity, setComplexity] = useState<ClaimComplexity | null>(null);

  const [loading, setLoading] = useState(false);
  const [runningWorkflow, setRunningWorkflow] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [workflowSuccessMsg, setWorkflowSuccessMsg] = useState('');

  // Fetch list of claims for the dropdown selector
  useEffect(() => {
    const fetchClaimsList = async () => {
      try {
        const claimsList = await claimsService.list();
        setAllClaims(claimsList);
        if (!selectedClaimId && claimsList.length > 0) {
          setSelectedClaimId(String(claimsList[0].id));
          setSearchParams({ claimId: String(claimsList[0].id) });
        }
      } catch (e) {
        console.error('Failed to load claims list for selector:', e);
      }
    };
    fetchClaimsList();
  }, []);

  // When selectedClaimId changes, fetch complete investigation dataset
  const loadInvestigationDossier = async (id: string) => {
    if (!id) return;
    try {
      setLoading(true);
      setWorkflowSuccessMsg('');
      const [claimData, statusData, compData] = await Promise.all([
        claimsService.getById(id),
        investigationService.getStatus(id).catch(() => ({ agent_runs: [], findings: [], risk_score: null, report: null })),
        claimsService.getComplexity(id).catch(() => null)
      ]);

      setClaim(claimData);
      setFindings(statusData.findings || []);
      setRuns(statusData.agent_runs || []);
      setReport(statusData.report || null);
      setComplexity(compData);

      if (statusData.risk_score !== null && statusData.risk_score !== undefined) {
        try {
          const ra = await investigationService.getRiskAssessment(id);
          setRiskAssessment(ra);
        } catch {}
      } else {
        setRiskAssessment(null);
      }
    } catch (e) {
      console.error('Failed to load investigation dossier:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedClaimId) {
      loadInvestigationDossier(selectedClaimId);
    }
  }, [selectedClaimId]);

  const handleSelectChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newId = e.target.value;
    setSelectedClaimId(newId);
    setSearchParams({ claimId: newId });
  };

  const handleRunInvestigation = async () => {
    if (!selectedClaimId) return;
    try {
      setRunningWorkflow(true);
      setWorkflowSuccessMsg('');
      await investigationService.trigger(selectedClaimId);
      setWorkflowSuccessMsg('LangGraph 5-Agent multi-agent workflow completed successfully!');
      await loadInvestigationDossier(selectedClaimId);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Multi-agent execution encountered an error.');
    } finally {
      setRunningWorkflow(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!selectedClaimId || !claim) return;
    try {
      setDownloadingPdf(true);
      await investigationService.downloadPdf(selectedClaimId, claim.claim_number);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to download PDF report. Ensure investigation is complete.');
    } finally {
      setDownloadingPdf(false);
    }
  };

  const AGENTS = [
    { key: 'document extraction', name: '1. Document Extraction Agent', role: 'PyMuPDF & Tesseract OCR entity parser' },
    { key: 'policy validation', name: '2. Policy Coverage Agent', role: 'Validity & exclusions RAG verification' },
    { key: 'cross-document', name: '3. Cross-Document Consistency Agent', role: 'Deterministic contradiction engine' },
    { key: 'risk assessment', name: '4. Explainable Risk Assessment Agent', role: 'Evidence-based weighted scoring (0-100)' },
    { key: 'investigation report', name: '5. Investigation Reporting Agent', role: 'Synthesizes explainable dossier' }
  ];

  return (
    <div className="space-y-6">
      {/* Top Banner & Claim Selector */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-brand-50 text-brand-700">
              <Bot className="w-5 h-5" />
            </span>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">AI Multi-Agent Investigation Dossier</h1>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Autonomous LangGraph pipeline: 5 cooperating agents, evidence-based weighted risk scoring, and RAG policy retrieval.
          </p>
        </div>

        {/* Claim Selector & Trigger */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative">
            <select
              value={selectedClaimId}
              onChange={handleSelectChange}
              className="px-3.5 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-mono font-semibold text-slate-800 focus:outline-none focus:border-brand-500"
            >
              {allClaims.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.claim_number} - {c.customer_name} ({c.category.toUpperCase()})
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={handleRunInvestigation}
            disabled={runningWorkflow || loading || !selectedClaimId}
            className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-bold text-xs flex items-center gap-2 shadow-md shadow-brand-500/20 disabled:opacity-50 transition-all"
          >
            {runningWorkflow ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Running 5 AI Agents...</span>
              </>
            ) : (
              <>
                <Zap className="w-3.5 h-3.5 text-amber-300" />
                <span>Run AI Investigation</span>
              </>
            )}
          </button>

          <button
            onClick={handleDownloadPdf}
            disabled={downloadingPdf || runningWorkflow || loading || !report}
            className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs flex items-center gap-2 shadow-sm disabled:opacity-40 transition-all"
            title={!report ? "Run investigation first to generate report" : "Download PDF report"}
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
        </div>
      </div>

      {workflowSuccessMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{workflowSuccessMsg}</span>
        </div>
      )}

      {loading && !claim ? (
        <div className="flex flex-col items-center justify-center h-80 gap-3 text-slate-500">
          <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
          <p className="text-sm font-mono">Synthesizing multi-agent intelligence...</p>
        </div>
      ) : !claim ? (
        <div className="p-12 text-center text-slate-400">Select a claim to begin investigation analysis.</div>
      ) : (
        <div className="space-y-6">
          {/* Claim Summary Strip */}
          <div className="bg-slate-900 text-white p-4 rounded-xl flex flex-wrap items-center justify-between gap-4 font-mono text-xs">
            <div className="flex items-center gap-3">
              <span className="font-bold text-sm text-brand-300">{claim.claim_number}</span>
              <span className="text-slate-400 font-sans">|</span>
              <span className="font-sans font-semibold">{claim.customer_name}</span>
              <span className="text-slate-400 font-sans">|</span>
              <span className="capitalize">{claim.category} Insurance</span>
            </div>
            <div className="flex items-center gap-4">
              <span>Amount: ₹{Number(claim.claim_amount).toLocaleString()}</span>
              <span className="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30 uppercase text-[10px]">
                {claim.status}
              </span>
            </div>
          </div>

          {/* 5 LangGraph AI Agents Pipeline Visualizer */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-900 mb-1 flex items-center gap-2">
              <Cpu className="w-4 h-4 text-brand-600" /> LangGraph 5-Agent State Architecture
            </h2>
            <p className="text-xs text-slate-500 mb-6">
              Cooperating specialized AI agents communicating via verified evidence state blackboard.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
              {AGENTS.map((agent, index) => {
                const run = runs.find((r) => r.agent_name.toLowerCase().includes(agent.key) || r.agent_name.toLowerCase().includes(agent.name.toLowerCase()));
                const isExecuted = Boolean(run);
                return (
                  <div
                    key={index}
                    className={`p-3.5 rounded-xl border text-xs flex flex-col justify-between transition-all ${
                      isExecuted
                        ? 'border-emerald-200 bg-emerald-50/40'
                        : 'border-slate-200 bg-slate-50/70'
                    }`}
                  >
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-[10px] font-mono font-bold uppercase text-slate-400">Agent {index + 1}</span>
                        {isExecuted ? (
                          <span className="w-2 h-2 rounded-full bg-emerald-500" title="Executed successfully" />
                        ) : (
                          <span className="w-2 h-2 rounded-full bg-slate-300" title="Pending execution" />
                        )}
                      </div>
                      <h3 className="font-bold text-slate-800 text-xs leading-snug">{agent.name}</h3>
                      <p className="text-[11px] text-slate-500 mt-1">{agent.role}</p>
                    </div>

                    <div className="mt-3 pt-2 border-t border-slate-200/60 text-[10px] text-slate-400 font-mono">
                      {run ? `Duration: ${run.execution_time_ms || 120}ms` : 'Ready to invoke'}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Evidence-Based Risk Analysis & Weighted Score Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Evidence-Based Risk Analysis Card */}
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <Activity className="w-4 h-4 text-brand-600" />
                  <h2 className="text-sm font-bold text-slate-900">Evidence-Based Risk Analysis</h2>
                </div>
                {riskAssessment ? (
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-bold uppercase border ${
                      riskAssessment.assessment_complete
                        ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                        : 'bg-amber-50 text-amber-800 border-amber-200'
                    }`}
                  >
                    {riskAssessment.assessment_complete ? 'Assessment Complete' : 'Incomplete Assessment'}
                  </span>
                ) : null}
              </div>

              {riskAssessment ? (
                <div className="space-y-4 text-xs">
                  {/* Key Indicators Grid */}
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 font-mono">
                      <span className="text-slate-400 text-[10px] block uppercase font-sans">Financial Amount Ratio:</span>
                      <span className="text-base font-bold text-slate-900 mt-0.5 block">
                        {riskAssessment.amount_ratio !== null && riskAssessment.amount_ratio !== undefined
                          ? `${riskAssessment.amount_ratio.toFixed(2)}x`
                          : 'N/A'}
                      </span>
                      <span className="text-[10px] text-slate-500 font-sans">
                        Claimed / Estimated Repair
                      </span>
                    </div>

                    <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 font-mono">
                      <span className="text-slate-400 text-[10px] block uppercase font-sans">Submission Delay:</span>
                      <span className="text-base font-bold text-slate-900 mt-0.5 block">
                        {riskAssessment.submission_delay_days !== null && riskAssessment.submission_delay_days !== undefined
                          ? `${riskAssessment.submission_delay_days} days`
                          : 'N/A'}
                      </span>
                      <span className="text-[10px] text-slate-500 font-sans">
                        Incident to Stored Submission Date
                      </span>
                    </div>
                  </div>

                  {/* Category-wise Risk Contribution */}
                  <div>
                    <h4 className="text-[11px] font-bold text-slate-500 uppercase tracking-wider mb-2">
                      Category-Wise Risk Contribution
                    </h4>
                    <div className="space-y-2">
                      {[
                        { key: 'financial_inconsistencies', label: 'Financial Inconsistencies', max: 30 },
                        { key: 'cross_document_contradictions', label: 'Cross-Document Contradictions', max: 30 },
                        { key: 'missing_mandatory_documents', label: 'Missing Mandatory Documents', max: 20 },
                        { key: 'submission_delay', label: 'Claim Submission Delay', max: 10 },
                        { key: 'identity_inconsistencies', label: 'Identity Inconsistencies', max: 10 },
                      ].map((cat) => {
                        const pts = (riskAssessment.category_breakdown as any)?.[cat.key] ?? 0;
                        const pct = Math.min(100, (pts / cat.max) * 100);
                        return (
                          <div key={cat.key} className="space-y-1">
                            <div className="flex justify-between text-[11px]">
                              <span className="font-medium text-slate-700">{cat.label}</span>
                              <span className="font-mono font-bold text-slate-900">{pts} / {cat.max}</span>
                            </div>
                            <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                              <div
                                className={`h-2 rounded-full transition-all ${
                                  pct >= 75 ? 'bg-rose-500' : pct >= 40 ? 'bg-amber-500' : pct > 0 ? 'bg-blue-500' : 'bg-emerald-400'
                                }`}
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Incomplete Assessment Warnings */}
                  {riskAssessment.incomplete_reasons && riskAssessment.incomplete_reasons.length > 0 && (
                    <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 space-y-1">
                      <span className="font-bold text-[11px] uppercase block">Manual Verification Needed</span>
                      <ul className="list-disc list-inside text-[11px] space-y-0.5">
                        {riskAssessment.incomplete_reasons.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Missing Mandatory Documents */}
                  {riskAssessment.missing_documents && riskAssessment.missing_documents.length > 0 && (
                    <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                      <span className="font-bold text-[11px] text-slate-700 uppercase block mb-1">Missing Mandatory Evidence</span>
                      <div className="flex flex-wrap gap-1.5">
                        {riskAssessment.missing_documents.map((doc, i) => (
                          <span key={i} className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-[11px] font-semibold capitalize">
                            {doc.replace(/_/g, ' ')}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Separate Policy Coverage Issues */}
                  {riskAssessment.coverage_issues && riskAssessment.coverage_issues.length > 0 && (
                    <div className="p-3 rounded-lg bg-blue-50 border border-blue-200 text-blue-900 space-y-1">
                      <span className="font-bold text-[11px] uppercase block">Policy Coverage Eligibility Notes (Separate from Fraud Risk)</span>
                      <ul className="list-disc list-inside text-[11px] space-y-0.5">
                        {riskAssessment.coverage_issues.map((ci, i) => (
                          <li key={i}>{ci.explanation}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Governance Disclaimer */}
                  <p className="text-[10px] text-slate-400 italic pt-2 border-t border-slate-100">
                    {riskAssessment.governance_disclaimer}
                  </p>
                </div>
              ) : (
                <div className="py-6 text-center text-slate-400 text-xs">
                  Run investigation to generate evidence-based risk analysis.
                </div>
              )}
            </div>

            {/* Explainable Risk Score Gauge Card */}
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-brand-600" />
                  <h2 className="text-sm font-bold text-slate-900">Explainable Evidence-Backed Risk Score</h2>
                </div>
                {riskAssessment ? (
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-bold uppercase ${
                      riskAssessment.risk_category === 'high'
                        ? 'bg-rose-100 text-rose-800'
                        : riskAssessment.risk_category === 'medium'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {riskAssessment.risk_level || riskAssessment.risk_category} Risk
                  </span>
                ) : null}
              </div>

              {riskAssessment ? (
                <div className="space-y-4 text-xs">
                  {/* Gauge Display */}
                  <div className="flex items-center gap-6 p-4 rounded-xl bg-slate-50 border border-slate-200">
                    <div
                      className={`w-20 h-20 rounded-2xl flex flex-col items-center justify-center font-extrabold text-2xl shrink-0 shadow-md ${
                        riskAssessment.risk_category === 'high'
                          ? 'bg-rose-600 text-white shadow-rose-500/20'
                          : riskAssessment.risk_category === 'medium'
                          ? 'bg-amber-500 text-white shadow-amber-500/20'
                          : 'bg-emerald-600 text-white shadow-emerald-500/20'
                      }`}
                    >
                      <span>{riskAssessment.risk_score}</span>
                      <span className="text-[10px] font-normal uppercase tracking-wider">/ 100</span>
                    </div>

                    <div className="space-y-1">
                      <div className="font-bold text-slate-900 text-sm">
                        {riskAssessment.recommendation}
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            riskAssessment.human_review_required
                              ? 'bg-amber-100 text-amber-800 border border-amber-200'
                              : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                          }`}
                        >
                          {riskAssessment.human_review_required ? 'Human Review Required' : 'Routine Officer Review'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 leading-relaxed">
                        {riskAssessment.explanation}
                      </p>
                    </div>
                  </div>

                  {/* Factor Breakdown */}
                  {riskAssessment.factor_breakdown && riskAssessment.factor_breakdown.length > 0 ? (
                    <div>
                      <h4 className="text-[11px] font-bold text-slate-500 uppercase tracking-wider mb-2">
                        Weighted Factor Breakdown
                      </h4>
                      <div className="space-y-2">
                        {riskAssessment.factor_breakdown.map((f, i) => (
                          <div key={i} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 flex items-center justify-between text-xs">
                            <div>
                              <span className="font-semibold text-slate-800">{f.factor || f.rule}</span>
                              <div className="text-[11px] text-slate-500">{f.explanation || f.reason}</div>
                            </div>
                            <span className="font-mono font-bold text-rose-600 ml-3 shrink-0">
                              +{f.points} pts
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : riskAssessment.assessment_complete && !riskAssessment.human_review_required ? (
                    <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs">
                      No weighted risk factors triggered across verified documentary checks.
                    </div>
                  ) : (
                    <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                      Manual verification required due to incomplete evidence, unresolved findings, or policy coverage notes.
                    </div>
                  )}
                </div>
              ) : (
                <div className="py-6 text-center text-slate-400 text-xs">
                  Run investigation to compute explainable risk breakdown.
                </div>
              )}
            </div>
          </div>

          {/* Investigation Report Card */}
          {report && (
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-brand-600" />
                  <h2 className="text-sm font-bold text-slate-900">Synthesized Investigation Report</h2>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleDownloadPdf}
                    disabled={downloadingPdf}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 font-bold text-xs border border-brand-200 transition-all disabled:opacity-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download PDF</span>
                  </button>
                  <span className="px-2.5 py-1 rounded-full text-xs font-bold uppercase bg-slate-100 text-slate-800 font-mono">
                    Recommended: {report.recommended_action.replace('_', ' ')}
                  </span>
                </div>
              </div>

              <div className="space-y-4 text-xs">
                {/* Executive Summary */}
                <div>
                  <h4 className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-1">
                    Executive Summary
                  </h4>
                  <p className="p-3.5 bg-slate-50 rounded-lg text-slate-700 leading-relaxed border border-slate-200 font-sans">
                    {report.executive_summary || report.summary}
                  </p>
                </div>

                {/* Key Findings List */}
                {report.findings && report.findings.length > 0 && (
                  <div>
                    <h4 className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                      Key Evidentiary Findings
                    </h4>
                    <div className="space-y-1.5">
                      {report.findings.map((f: any, i: number) => (
                        <div key={i} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-slate-700">
                          <span className="font-bold text-slate-900 mr-2">{f.title || f.field}:</span>
                          <span>{f.explanation}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* RAG Retrieved Policy Clauses */}
                {report.policy_clauses_applied && report.policy_clauses_applied.length > 0 && (
                  <div>
                    <h4 className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                      RAG-Retrieved Policy Clauses
                    </h4>
                    <div className="space-y-2">
                      {report.policy_clauses_applied.map((clause: any, i: number) => (
                        <div key={i} className="p-3 rounded-lg bg-blue-50/50 border border-blue-100 text-slate-700 font-mono text-[11px]">
                          <span className="font-bold text-blue-900 font-sans text-xs block mb-1">
                            {clause.clause_id || `Clause Ref ${i + 1}`}: {clause.title}
                          </span>
                          <p className="font-sans text-slate-600">{clause.text || clause.description}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
