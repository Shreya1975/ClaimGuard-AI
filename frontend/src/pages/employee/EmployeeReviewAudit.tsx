import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate, Link } from 'react-router-dom';
import {
  UserCheck,
  CheckCircle2,
  AlertTriangle,
  ShieldAlert,
  FileQuestion,
  Send,
  ArrowRight,
  RefreshCw,
  History,
  Search,
  Filter,
  DollarSign,
  FileText,
  Lock,
  XCircle
} from 'lucide-react';
import {
  claimsService,
  investigationService,
  reviewService,
  auditService
} from '../../services/api';
import { Claim, AgentFinding, InvestigationReport, AuditLogItem } from '../../types';

export const EmployeeReviewAudit: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const claimIdParam = searchParams.get('claimId');
  const navigate = useNavigate();

  const [allClaims, setAllClaims] = useState<Claim[]>([]);
  const [selectedClaimId, setSelectedClaimId] = useState<string>(claimIdParam || '');
  const [claim, setClaim] = useState<Claim | null>(null);
  const [findings, setFindings] = useState<AgentFinding[]>([]);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(false);

  // Form State
  const [decisionType, setDecisionType] = useState('approve_routine');
  const [approvedAmount, setApprovedAmount] = useState<number | ''>('');
  const [notes, setNotes] = useState('');
  const [requestedDocs, setRequestedDocs] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');
  const [auditFilter, setAuditFilter] = useState('');

  // Fetch list of claims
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
        console.error('Failed to load claims for review selector:', e);
      }
    };
    fetchClaimsList();
  }, []);

  const loadClaimDetails = async (id: string) => {
    if (!id) return;
    try {
      setLoading(true);
      setSuccessMsg('');
      const [claimData, findingsData, repData, logsData] = await Promise.all([
        claimsService.getById(id),
        investigationService.getFindings(id).catch(() => []),
        investigationService.getReport(id).catch(() => null),
        auditService.getLogs(id).catch(() => [])
      ]);

      setClaim(claimData);
      setFindings(findingsData);
      setReport(repData);
      setAuditLogs(logsData);
      setApprovedAmount(claimData.claim_amount || claimData.estimated_damage_amount || '');

      setClaim(claimData);
      setFindings(findingsData);
      setReport(repData);

      // Do not automatically select a decision based on the AI recommendation.
      // The employee will manually choose the final adjudication action.

    } catch (e) {
      console.error('Failed to load review data for claim:', e);
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    if (selectedClaimId) {
      loadClaimDetails(selectedClaimId);
    }
  }, [selectedClaimId]);

  const handleSelectChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newId = e.target.value;
    setSelectedClaimId(newId);
    setSearchParams({ claimId: newId });
  };

  const handleSubmitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClaimId) return;

    if (!notes.trim()) {
      alert('Please provide mandatory investigator review notes justifying your decision.');
      return;
    }

    try {
      setSubmitting(true);
      const items = requestedDocs
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      await reviewService.submitDecision(selectedClaimId, {
        decision_type: decisionType,
        notes: notes.trim(),
        requested_items: items
      });

      setSuccessMsg(`Adjudication successfully recorded: ${decisionType.toUpperCase().replace('_', ' ')}`);
      await loadClaimDetails(selectedClaimId);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to record officer decision');
    } finally {
      setSubmitting(false);
    }
  };

  const filteredLogs = auditLogs.filter((log) => {
    if (!auditFilter) return true;
    return (
      log.action.toLowerCase().includes(auditFilter.toLowerCase()) ||
      log.entity_type.toLowerCase().includes(auditFilter.toLowerCase())
    );
  });

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-1.5 rounded-lg bg-emerald-50 text-emerald-700">
              <UserCheck className="w-5 h-5" />
            </span>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Claim Review & Human Adjudication</h1>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Human-in-the-loop final decision interface. AI recommends; certified officers adjudicate and record audit entries.
          </p>
        </div>

        {/* Claim Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider hidden sm:inline">Select Claim:</span>
          <select
            value={selectedClaimId}
            onChange={handleSelectChange}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-mono font-semibold text-slate-800 focus:outline-none focus:border-brand-500"
          >
            {allClaims.map((c) => (
              <option key={c.id} value={c.id}>
                {c.claim_number} - {c.customer_name} ({c.status})
              </option>
            ))}
          </select>
        </div>
      </div>

      {successMsg && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {loading && !claim ? (
        <div className="flex flex-col items-center justify-center h-80 gap-3 text-slate-500">
          <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
          <p className="text-sm font-mono">Loading claim adjudication files...</p>
        </div>
      ) : !claim ? (
        <div className="p-12 text-center text-slate-400">Select a claim to begin adjudication review.</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left 2 Cols: Adjudication Form */}
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
              <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3 mb-6">
                Record Adjudication Decision for {claim.claim_number}
              </h2>

              <form onSubmit={handleSubmitDecision} className="space-y-6">
                {/* Decision Options */}
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2.5">
                    Adjudication Action *
                  </label>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <label
                      className={`p-4 rounded-xl border flex items-start gap-3 cursor-pointer transition-all ${decisionType === 'approve_routine'
                          ? 'border-emerald-500 bg-emerald-50/50 shadow-sm'
                          : 'border-slate-200 hover:border-slate-300'
                        }`}
                    >
                      <input
                        type="radio"
                        name="decision"
                        value="approve_routine"
                        checked={decisionType === 'approve_routine'}
                        onChange={(e) => setDecisionType(e.target.value)}
                        className="mt-1"
                      />
                      <div>
                        <div className="font-bold text-xs text-slate-900 flex items-center gap-1.5">
                          <CheckCircle2 className="w-4 h-4 text-emerald-600" /> Approve Routine Claim
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          Evidence verified, policy coverage confirmed, ready for payout.
                        </div>
                      </div>
                    </label>

                    <label
                      className={`p-4 rounded-xl border flex items-start gap-3 cursor-pointer transition-all ${decisionType === 'request_info'
                          ? 'border-amber-500 bg-amber-50/50 shadow-sm'
                          : 'border-slate-200 hover:border-slate-300'
                        }`}
                    >
                      <input
                        type="radio"
                        name="decision"
                        value="request_info"
                        checked={decisionType === 'request_info'}
                        onChange={(e) => setDecisionType(e.target.value)}
                        className="mt-1"
                      />
                      <div>
                        <div className="font-bold text-xs text-slate-900 flex items-center gap-1.5">
                          <FileQuestion className="w-4 h-4 text-amber-600" /> Request Additional Info
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          Missing invoices, unclear photos, or clarification required from policyholder.
                        </div>
                      </div>
                    </label>

                    <label
                      className={`p-4 rounded-xl border flex items-start gap-3 cursor-pointer transition-all ${decisionType === 'escalate'
                          ? 'border-rose-500 bg-rose-50/50 shadow-sm'
                          : 'border-slate-200 hover:border-slate-300'
                        }`}
                    >
                      <input
                        type="radio"
                        name="decision"
                        value="escalate"
                        checked={decisionType === 'escalate'}
                        onChange={(e) => setDecisionType(e.target.value)}
                        className="mt-1"
                      />
                      <div>
                        <div className="font-bold text-xs text-slate-900 flex items-center gap-1.5">
                          <ShieldAlert className="w-4 h-4 text-rose-600" /> Escalate to SIU
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          High contradiction risk, duplicate invoices, or suspected fraudulent activity.
                        </div>
                      </div>
                    </label>

                    <label
                      className={`p-4 rounded-xl border flex items-start gap-3 cursor-pointer transition-all ${decisionType === 'close_claim'
                          ? 'border-slate-500 bg-slate-100/50 shadow-sm'
                          : 'border-slate-200 hover:border-slate-300'
                        }`}
                    >
                      <input
                        type="radio"
                        name="decision"
                        value="close_claim"
                        checked={decisionType === 'close_claim'}
                        onChange={(e) => setDecisionType(e.target.value)}
                        className="mt-1"
                      />
                      <div>
                        <div className="font-bold text-xs text-slate-900 flex items-center gap-1.5">
                          <XCircle className="w-4 h-4 text-slate-600" /> Close Claim
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          Mark claim settled, withdrawn by customer, or formally closed.
                        </div>
                      </div>
                    </label>
                  </div>
                </div>

                {/* Approved Amount Field */}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                    Authorized Settlement Amount (₹)
                  </label>
                  <div className="relative max-w-xs">
                    <DollarSign className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="number"
                      value={approvedAmount}
                      onChange={(e) => setApprovedAmount(e.target.value ? Number(e.target.value) : '')}
                      className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-semibold text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                      placeholder="e.g. 43500"
                    />
                  </div>
                </div>

                {/* Requested Documents field if request_info selected */}
                {decisionType === 'request_info' && (
                  <div className="p-4 rounded-xl bg-amber-50/60 border border-amber-200 space-y-2">
                    <label className="block text-xs font-bold text-amber-900">
                      Requested Items (Comma Separated) *
                    </label>
                    <input
                      type="text"
                      value={requestedDocs}
                      onChange={(e) => setRequestedDocs(e.target.value)}
                      placeholder="e.g. Original repair invoice, Police FIR copy, High-res bumper photo"
                      className="w-full px-3 py-2 bg-white border border-amber-300 rounded-lg text-xs text-slate-900 focus:outline-none focus:ring-1 focus:ring-amber-500"
                    />
                    <p className="text-[11px] text-amber-700">
                      These items will immediately appear in the policyholder's customer portal under "Action Required".
                    </p>
                  </div>
                )}

                {/* Investigator Notes */}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                    Officer Findings & Rationale Notes *
                  </label>
                  <textarea
                    rows={4}
                    required
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Document your evidence review findings, justification for approval/escalation, and relevant policy considerations..."
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500 leading-relaxed font-sans"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="px-6 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-bold text-xs flex items-center gap-2 shadow-md shadow-brand-500/20 disabled:opacity-50 transition-all"
                >
                  <Send className="w-3.5 h-3.5" />
                  {submitting ? 'Recording Adjudication...' : 'Record Adjudication Decision'}
                </button>
              </form>
            </div>
          </div>

          {/* Right Col: Evidence Reference & Compliance */}
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm text-xs space-y-4">
              <h3 className="font-bold text-slate-900 border-b border-slate-100 pb-3">
                Claim Intelligence Summary
              </h3>

              <div className="space-y-2">
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Claim Amount:</span>
                  <span className="font-bold text-slate-800">₹{Number(claim.claim_amount).toLocaleString()}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Complexity:</span>
                  <span className="font-bold uppercase text-brand-700">{claim.complexity_level || 'Low'}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Risk Tier:</span>
                  <span className={`font-bold uppercase ${
                    claim.risk_category === 'high' ? 'text-rose-600' :
                    claim.risk_category === 'medium' ? 'text-amber-600' : 'text-emerald-700'
                  }`}>
                    {claim.risk_level || claim.risk_category || 'Pending'}
                  </span>
                </div>
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">AI Risk Score:</span>
                  <span className="font-bold text-slate-900">{claim.risk_score ?? 'Unscored'} / 100</span>
                </div>
                <div className="flex justify-between py-1">
                  <span className="text-slate-500">Active Findings:</span>
                  <span className="font-bold text-rose-600">{findings.length} contradictions/flags</span>
                </div>
              </div>

              {report && (
                <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 mt-4">
                  <span className="font-bold text-slate-800 block mb-1">AI Recommendation:</span>
                  <p className="text-[11px] text-slate-600 italic leading-relaxed">
                    "{report.executive_summary || report.summary}"
                  </p>
                </div>
              )}
            </div>

            <div className="bg-slate-900 text-white rounded-xl p-5 shadow-sm text-xs space-y-2 font-mono">
              <div className="flex items-center gap-2 text-brand-300 font-bold font-sans">
                <Lock className="w-4 h-4" /> Compliance & Audit Trail
              </div>
              <p className="text-[11px] text-slate-300 font-sans leading-relaxed">
                All officer decisions, finding overrides, and additional document requests are cryptographically timestamped and committed to the immutable PostgreSQL audit ledger.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Full Compliance Audit Trail Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden mt-8">
        <div className="p-6 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <History className="w-4 h-4 text-brand-600" /> Compliance Audit Trail
            </h2>
            <p className="text-xs text-slate-500">Immutable ledger of FNOL, document uploads, AI findings, and officer reviews</p>
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Filter by action or entity..."
              value={auditFilter}
              onChange={(e) => setAuditFilter(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:border-brand-500"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
              <tr>
                <th className="px-6 py-3.5">Timestamp</th>
                <th className="px-6 py-3.5">User / Actor</th>
                <th className="px-6 py-3.5">Action Code</th>
                <th className="px-6 py-3.5">Entity</th>
                <th className="px-6 py-3.5">Audit Telemetry Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700 font-mono text-[11px]">
              {filteredLogs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50 transition-colors">
                  <td className="px-6 py-3 text-slate-500 whitespace-nowrap">
                    {new Date(log.created_at || log.timestamp || Date.now()).toLocaleString()}
                  </td>
                  <td className="px-6 py-3 font-sans font-semibold text-slate-900">
                    {log.user_name || 'System / AI'}
                  </td>
                  <td className="px-6 py-3 font-bold text-brand-700">
                    {log.action}
                  </td>
                  <td className="px-6 py-3 text-slate-600">
                    {log.entity_type} #{log.entity_id}
                  </td>
                  <td className="px-6 py-3 text-slate-600 max-w-sm truncate" title={JSON.stringify(log.details)}>
                    {JSON.stringify(log.details)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
