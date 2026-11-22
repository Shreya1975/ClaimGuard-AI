import React, { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import {
  UserCheck,
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  FileQuestion,
  Send,
  ArrowRight,
  RefreshCw,
  Info
} from 'lucide-react';
import { claimsService, investigationService, reviewService } from '../services/api';
import { Claim, AgentFinding, InvestigationReport } from '../types';

export const HumanReview: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [loading, setLoading] = useState(true);

  // Review Form
  const [decisionType, setDecisionType] = useState('approve_routine');
  const [notes, setNotes] = useState('');
  const [requestedDocs, setRequestedDocs] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, findingsData, repData] = await Promise.all([
        claimsService.getById(id),
        investigationService.getFindings(id),
        investigationService.getReport(id).catch(() => null)
      ]);
      setClaim(claimData);
      setFindings(findingsData);
      setReport(repData);

      // Pre-select decision based on recommended action if available
      const [decisionType, setDecisionType] = useState('approve_routine');
    } catch (e) {
      console.error('Failed to load review data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleSubmitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id) return;
    try {
      setSubmitting(true);
      // Requested documents are required only for request_info
      const items =
        decisionType === 'request_info'
          ? requestedDocs.split(',').map(s => s.trim()).filter(Boolean)
          : [];

      // Validate only when requesting additional information
      if (decisionType === 'request_info' && items.length === 0) {
        alert('Please enter the documents you want to request.');
        return;
      }

      await reviewService.submitDecision(id, {
        decision_type: decisionType,
        notes,
        requested_items: items
      });
      alert(`Decision recorded successfully: ${decisionType.toUpperCase()}`);
      navigate(`/claims/${id}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to record officer decision');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Loading Officer Review Queue...</p>
      </div>
    );
  }

  if (!claim) {
    return <div className="p-8 text-center text-slate-500">Claim not found.</div>;
  }

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
              {claim.claim_number}
            </span>
            <span className="text-xs text-slate-400">• Human-in-the-Loop Governance</span>
          </div>
          <h1 className="text-xl font-bold text-slate-900">Authorized Officer Review & Decision</h1>
          <p className="text-xs text-slate-500 mt-0.5">Final binding authority rests exclusively with authorized human claims adjusters</p>
        </div>

        <div className="flex items-center gap-2 text-xs font-semibold px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700">
          <UserCheck className="w-4 h-4 text-brand-600" />
          <span>Status: {claim.status.replace('_', ' ').toUpperCase()}</span>
        </div>
      </div>

      {/* Sub Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs font-medium">
        <Link to={`/claims/${id}`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Overview & Documents</Link>
        <Link to={`/claims/${id}/investigation`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">AI Investigation Dossier</Link>
        <Link to={`/claims/${id}/risk`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Risk Assessment</Link>
        <Link to={`/claims/${id}/review`} className="px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold">Human Officer Review</Link>
        <Link to={`/claims/${id}/audit`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Audit History</Link>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: AI Recommendations & Evidence Summary */}
        <div className="lg:col-span-1 space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <h2 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
              AI Recommendation
            </h2>
            <div className="p-3 bg-brand-50 border border-brand-200 rounded-lg">
              <span className="text-xs text-brand-800 font-semibold uppercase block mb-1">
                {report?.recommended_action.replace(/_/g, ' ') || 'Routine Review'}
              </span>
              <p className="text-xs text-brand-900/80 leading-relaxed">
                {report?.executive_summary || "Multi-agent evaluation recommends officer verification of supporting receipts."}
              </p>
            </div>
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <h2 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
              Unresolved Discrepancies ({findings.filter(f => !f.is_resolved).length})
            </h2>
            {findings.filter(f => !f.is_resolved).length === 0 ? (
              <p className="text-xs text-slate-400">All findings verified or resolved.</p>
            ) : (
              <div className="space-y-2">
                {findings.filter(f => !f.is_resolved).map((f) => (
                  <div key={f.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <div className="font-semibold text-slate-800 capitalize">{f.field.replace(/_/g, ' ')}</div>
                    <div className="text-slate-600 text-[11px] mt-0.5">{f.explanation}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column (2 cols wide): Decision Form */}
        <div className="lg:col-span-2">
          <form onSubmit={handleSubmitDecision} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
            <div>
              <h2 className="text-base font-bold text-slate-900">Officer Decision Determination</h2>
              <p className="text-xs text-slate-500 mt-0.5">Select administrative action and document official reasoning for the audit trail.</p>
            </div>

            {/* Decision Types */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <label className={`p-4 rounded-xl border cursor-pointer transition-all ${decisionType === 'approve_routine'
                ? 'bg-emerald-50/70 border-emerald-500 ring-2 ring-emerald-500/20'
                : 'bg-white border-slate-200 hover:border-slate-300'
                }`}>
                <input
                  type="radio"
                  name="decision"
                  value="approve_routine"
                  checked={decisionType === 'approve_routine'}
                  onChange={(e) => setDecisionType(e.target.value)}
                  className="hidden"
                />
                <CheckCircle2 className="w-5 h-5 text-emerald-600 mb-2" />
                <div className="font-semibold text-xs text-slate-900">Approve Routine</div>
                <p className="text-[11px] text-slate-500 mt-0.5">Proceed claim to settlement disbursement</p>
              </label>

              <label className={`p-4 rounded-xl border cursor-pointer transition-all ${decisionType === 'request_info'
                ? 'bg-amber-50/70 border-amber-500 ring-2 ring-amber-500/20'
                : 'bg-white border-slate-200 hover:border-slate-300'
                }`}>
                <input
                  type="radio"
                  name="decision"
                  value="request_info"
                  checked={decisionType === 'request_info'}
                  onChange={(e) => setDecisionType(e.target.value)}
                  className="hidden"
                />
                <FileQuestion className="w-5 h-5 text-amber-600 mb-2" />
                <div className="font-semibold text-xs text-slate-900">Request Documents</div>
                <p className="text-[11px] text-slate-500 mt-0.5">Ask policyholder for clarifications</p>
              </label>

              <label className={`p-4 rounded-xl border cursor-pointer transition-all ${decisionType === 'escalate'
                ? 'bg-purple-50/70 border-purple-500 ring-2 ring-purple-500/20'
                : 'bg-white border-slate-200 hover:border-slate-300'
                }`}>
                <input
                  type="radio"
                  name="decision"
                  value="escalate"
                  checked={decisionType === 'escalate'}
                  onChange={(e) => setDecisionType(e.target.value)}
                  className="hidden"
                />
                <ShieldAlert className="w-5 h-5 text-purple-600 mb-2" />
                <div className="font-semibold text-xs text-slate-900">Escalate to SIU</div>
                <p className="text-[11px] text-slate-500 mt-0.5">Refer to Forensic Fraud Unit</p>
              </label>
            </div>

            {/* Requested Items (if requesting info) */}
            {decisionType === 'request_info' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Requested Documents / Clarifications (Comma separated) *
                </label>

                <input
                  type="text"
                  required
                  value={requestedDocs}
                  onChange={(e) => setRequestedDocs(e.target.value)}
                  placeholder="e.g. Police FIR copy, Repair invoice"
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            )}{decisionType === 'request_info' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Requested Documents / Clarifications (Comma separated) *
                </label>

                <input
                  type="text"
                  required
                  value={requestedDocs}
                  onChange={(e) => setRequestedDocs(e.target.value)}
                  placeholder="e.g. Police FIR copy, Repair invoice"
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            )}{decisionType === 'request_info' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Requested Documents / Clarifications (Comma separated) *
                </label>

                <input
                  type="text"
                  required
                  value={requestedDocs}
                  onChange={(e) => setRequestedDocs(e.target.value)}
                  placeholder="e.g. Police FIR copy, Repair invoice"
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            )}
            {/* Adjuster Notes */}
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Official Review Notes & Legal Justification *
              </label>
              <textarea
                required
                rows={4}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Document the exact basis for this decision, including policy clauses referenced and adjuster findings..."
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500 leading-relaxed"
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="submit"
                disabled={submitting}
                className="flex items-center gap-2 px-6 py-2.5 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm shadow-brand-900/20 disabled:opacity-60"
              >
                <Send className="w-3.5 h-3.5" />
                {submitting ? 'Recording Audit Decision...' : 'Commit Binding Officer Decision'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
