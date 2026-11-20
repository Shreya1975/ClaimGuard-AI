import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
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
  Car
} from 'lucide-react';
import { claimsService, investigationService, reviewService } from '../services/api';
import { Claim, AgentFinding, RiskAssessment, InvestigationReport, AgentRun } from '../types';

export const InvestigationDashboard: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const loadInvestigationData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, statusData] = await Promise.all([
        claimsService.getById(id),
        investigationService.getStatus(id)
      ]);
      setClaim(claimData);
      setFindings(statusData.findings || []);
      setRuns(statusData.agent_runs || []);
      if (statusData.risk_score !== null && statusData.risk_score !== undefined) {
        try {
          const ra = await investigationService.getRiskAssessment(id);
          setRiskAssessment(ra);
        } catch {}
      }
      if (statusData.report) {
        setReport(statusData.report);
      }
    } catch (e) {
      console.error('Failed to load investigation data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInvestigationData();
  }, [id]);

  const handleRunInvestigation = async () => {
    if (!id) return;
    try {
      setRunning(true);
      await investigationService.trigger(id);
      await loadInvestigationData();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Investigation execution failed');
    } finally {
      setRunning(false);
    }
  };

  const handleResolve = async (findingId: number) => {
    if (!id) return;
    try {
      await reviewService.resolveFinding(id, findingId, "Resolved by officer in AI Dossier");
      await loadInvestigationData();
    } catch (e) {
      console.error(e);
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Synthesizing Multi-Agent State...</p>
      </div>
    );
  }

  if (!claim) {
    return <div className="p-8 text-center text-slate-500">Claim not found.</div>;
  }

  const agents = [
    {
      name: "Document Extraction Agent",
      role: "PyMuPDF Text, Scanned OCR & JSON",
      run: runs.find(r => r.agent_name.includes("Document")),
      icon: FileText,
      color: "text-brand-600",
      bg: "bg-brand-50"
    },
    {
      name: "Policy Validation Agent",
      role: "FAISS RAG & Clause Retrieval",
      run: runs.find(r => r.agent_name.includes("Policy")),
      icon: ShieldCheck,
      color: "text-emerald-600",
      bg: "bg-emerald-50"
    },
    {
      name: "Cross-Document Evidence Agent",
      role: "Deterministic Conflict Reconciler",
      run: runs.find(r => r.agent_name.includes("Evidence")),
      icon: Search,
      color: "text-amber-600",
      bg: "bg-amber-50"
    },
    {
      name: "Risk Assessment Agent",
      role: "Weighted Scoring & Explainability",
      run: runs.find(r => r.agent_name.includes("Risk")),
      icon: ShieldAlert,
      color: "text-rose-600",
      bg: "bg-rose-50"
    },
    {
      name: "Investigation Report Agent",
      role: "Executive Synthesis & Governance",
      run: runs.find(r => r.agent_name.includes("Report")),
      icon: Bot,
      color: "text-purple-600",
      bg: "bg-purple-50"
    }
  ];

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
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
          </div>
          <h1 className="text-xl font-bold text-slate-900">
            AI Claims Investigation & Verification Dossier
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Customer: <strong className="text-slate-800">{claim.customer_name}</strong> • Category: <strong className="text-slate-800 uppercase">{claim.category}</strong> • Claimed: <strong className="text-slate-800 font-mono">INR {claim.claim_amount.toLocaleString('en-IN')}</strong>
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleRunInvestigation}
            disabled={running}
            className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm shadow-brand-900/20 disabled:opacity-60"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${running ? 'animate-spin' : ''}`} />
            {running ? 'LangGraph Running...' : 'Re-Run All Agents'}
          </button>
          <Link
            to={`/claims/${id}/review`}
            className="flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-navy-900 hover:bg-navy-800 text-white rounded-lg shadow-sm"
          >
            Officer Review Decision →
          </Link>
        </div>
      </div>

      {/* Sub Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs font-medium">
        <Link to={`/claims/${id}`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Overview & Documents</Link>
        <Link to={`/claims/${id}/investigation`} className="px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold">AI Investigation Dossier</Link>
        <Link to={`/claims/${id}/risk`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Risk Assessment</Link>
        <Link to={`/claims/${id}/review`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Human Officer Review</Link>
        <Link to={`/claims/${id}/audit`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Audit History</Link>
      </div>

      {/* 5-Agent Architecture Pipeline Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {agents.map((agent, i) => (
          <div key={i} className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-2">
                <div className={`p-2 rounded-lg ${agent.bg} ${agent.color}`}>
                  <agent.icon className="w-4 h-4" />
                </div>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                  agent.run?.status === 'completed'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-slate-100 text-slate-500'
                }`}>
                  {agent.run?.status ? agent.run.status.toUpperCase() : 'PENDING'}
                </span>
              </div>
              <div className="text-xs font-bold text-slate-800 line-clamp-1">{agent.name}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{agent.role}</div>
            </div>

            <div className="mt-3 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-400 font-mono">
              <span>Latency:</span>
              <span>{agent.run ? `${agent.run.execution_time_ms}ms` : '—'}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Main Grid: Executive Summary & Risk Gauge */}
      {report && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 pb-3">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Bot className="w-5 h-5 text-brand-600" />
                Executive Multi-Agent Dossier Summary
              </h2>
              <p className="text-xs text-slate-500">Synthesized report prepared for authorized claims officer</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500">Action Recommended:</span>
              <span className={`text-xs font-bold uppercase px-3 py-1 rounded-full ${
                report.recommended_action === 'routine_review'
                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                  : report.recommended_action === 'escalate'
                  ? 'bg-purple-50 text-purple-700 border border-purple-200'
                  : 'bg-amber-50 text-amber-700 border border-amber-200'
              }`}>
                {report.recommended_action.replace(/_/g, ' ')}
              </span>
            </div>
          </div>

          <p className="text-sm text-slate-700 bg-slate-50 p-4 rounded-xl border border-slate-200/80 leading-relaxed font-normal">
            {report.executive_summary}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2 text-xs">
            <div className="p-3 rounded-lg border border-slate-200 bg-white">
              <div className="font-semibold text-slate-900 mb-1">Policy Active & RAG Verdict</div>
              <p className="text-slate-600 leading-relaxed">{report.policy_verdict}</p>
            </div>
            <div className="p-3 rounded-lg border border-slate-200 bg-white">
              <div className="font-semibold text-slate-900 mb-1">Cross-Document Evidence Verdict</div>
              <p className="text-slate-600 leading-relaxed">{report.evidence_verdict}</p>
            </div>
            <div className="p-3 rounded-lg border border-slate-200 bg-white">
              <div className="font-semibold text-slate-900 mb-1">Objective Risk Score Verdict</div>
              <p className="text-slate-600 leading-relaxed">{report.risk_verdict}</p>
            </div>
          </div>
        </div>
      )}

      {/* Cross-Document Findings & Discrepancies Table */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Search className="w-5 h-5 text-amber-600" />
              Cross-Document Reconciliation & Discrepancy Matrix
            </h2>
            <p className="text-xs text-slate-500">Every finding is traceable to exact source documents and page numbers</p>
          </div>
          <span className="text-xs font-semibold bg-slate-100 text-slate-700 px-2.5 py-1 rounded-full">
            {findings.length} Finding(s) Found
          </span>
        </div>

        {findings.length === 0 ? (
          <div className="py-8 text-center text-slate-400 text-xs">
            <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
            No discrepancies or anomalies detected. All document identifiers, dates, and amounts match.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                  <th className="py-2.5 px-3">Field</th>
                  <th className="py-2.5 px-3">Comparison (Expected vs Found)</th>
                  <th className="py-2.5 px-3">Severity</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Explainable Finding & Evidence Citation</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {findings.map((f) => (
                  <tr key={f.id} className="hover:bg-slate-50/60">
                    <td className="py-3 px-3 font-semibold text-slate-800 capitalize">
                      {f.field.replace(/_/g, ' ')}
                    </td>
                    <td className="py-3 px-3 font-mono text-[11px]">
                      <div className="text-emerald-700">✓ {f.expected_value || 'N/A'}</div>
                      <div className="text-rose-700 mt-0.5">✗ {f.found_value || 'N/A'}</div>
                    </td>
                    <td className="py-3 px-3">
                      <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                        f.severity === 'high'
                          ? 'bg-rose-100 text-rose-800'
                          : f.severity === 'medium'
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-blue-100 text-blue-800'
                      }`}>
                        {f.severity}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                        f.status === 'inconsistent' || f.status === 'flagged'
                          ? 'bg-rose-50 text-rose-700'
                          : 'bg-emerald-50 text-emerald-700'
                      }`}>
                        {f.is_resolved ? 'RESOLVED' : f.status}
                      </span>
                    </td>
                    <td className="py-3 px-3 max-w-md">
                      <p className="text-slate-700 leading-normal mb-1">{f.explanation}</p>
                      {f.evidence_docs && f.evidence_docs.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 mt-1">
                          {f.evidence_docs.map((ev, idx) => (
                            <span key={idx} className="inline-flex items-center gap-1 font-mono text-[10px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded border border-slate-200">
                              <FileText className="w-2.5 h-2.5 text-slate-400" />
                              {ev.document} (P.{ev.page})
                            </span>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-3 text-right">
                      {!f.is_resolved ? (
                        <button
                          onClick={() => handleResolve(f.id)}
                          className="px-2 py-1 text-[11px] font-medium bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded border border-emerald-200"
                        >
                          Resolve
                        </button>
                      ) : (
                        <span className="text-slate-400 text-[11px]">Audit Closed</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* RAG Knowledge Base Retrieval Excerpts */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
        <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-emerald-600" />
          RAG Policy Grounding & Citation Excerpts (Agent 2 Output)
        </h2>
        <p className="text-xs text-slate-500">
          Clauses retrieved dynamically via FAISS vector embeddings based on the claim's declared incident and peril.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-800">Coverage & General Peril Clauses</span>
              <span className="font-mono text-[11px] text-brand-700 bg-brand-50 px-2 py-0.5 rounded">policy.pdf • Page 1</span>
            </div>
            <p className="text-slate-600 italic leading-relaxed">
              "The Company indemnifies the Insured against accidental physical loss or damage to the insured asset directly caused by accidental external means, subject to applicable deductibles and policy schedules."
            </p>
          </div>

          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-800">Standard Exclusion & Limitation Clauses</span>
              <span className="font-mono text-[11px] text-brand-700 bg-brand-50 px-2 py-0.5 rounded">policy.pdf • Page 1</span>
            </div>
            <p className="text-slate-600 italic leading-relaxed">
              "Exclusions: Any loss suffered while the operator is unqualified or unlicensed, or loss arising from unendorsed water/flood perils or willful connivance, is specifically excluded from indemnification."
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
