import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  History, 
  User, 
  Bot, 
  FileText, 
  ShieldAlert, 
  Clock, 
  CheckCircle2, 
  RefreshCw,
  AlertTriangle
} from 'lucide-react';
import { claimsService, auditService } from '../services/api';
import { Claim, AuditLogItem } from '../types';

export const AuditHistory: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, auditData] = await Promise.all([
        claimsService.getById(id),
        auditService.getLogs(id)
      ]);
      setClaim(claimData);
      setLogs(auditData);
    } catch (e) {
      console.error('Failed to load audit logs:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Retrieving Tamper-Evident Audit Ledger...</p>
      </div>
    );
  }

  if (!claim) {
    return <div className="p-8 text-center text-slate-500">Claim not found.</div>;
  }

  const getActionIcon = (action: string) => {
    if (action.includes('AGENT')) return <Bot className="w-4 h-4 text-purple-600" />;
    if (action.includes('DOCUMENT')) return <FileText className="w-4 h-4 text-brand-600" />;
    if (action.includes('RISK')) return <ShieldAlert className="w-4 h-4 text-rose-600" />;
    if (action.includes('REVIEW')) return <CheckCircle2 className="w-4 h-4 text-emerald-600" />;
    return <Clock className="w-4 h-4 text-slate-500" />;
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
              {claim.claim_number}
            </span>
            <span className="text-xs text-slate-400">• Statutory Audit Log</span>
          </div>
          <h1 className="text-xl font-bold text-slate-900">Immutable Investigation Audit Trail</h1>
          <p className="text-xs text-slate-500 mt-0.5">Complete chronological log of file ingests, agent runs, score calculations, and human officer decisions</p>
        </div>

        <button
          onClick={loadData}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium border border-slate-200 rounded-lg text-slate-700 hover:bg-slate-50 shadow-sm"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Ledger
        </button>
      </div>

      {/* Sub Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs font-medium">
        <Link to={`/claims/${id}`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Overview & Documents</Link>
        <Link to={`/claims/${id}/investigation`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">AI Investigation Dossier</Link>
        <Link to={`/claims/${id}/risk`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Risk Assessment</Link>
        <Link to={`/claims/${id}/review`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Human Officer Review</Link>
        <Link to={`/claims/${id}/audit`} className="px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold">Audit History</Link>
      </div>

      {/* Audit Timeline */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
            Chronological Events ({logs.length})
          </h2>
          <span className="text-xs text-slate-500">Ordered by Timestamp Descending</span>
        </div>

        {logs.length === 0 ? (
          <div className="py-8 text-center text-slate-400 text-xs">
            No audit records logged yet.
          </div>
        ) : (
          <div className="relative pl-6 space-y-6 before:absolute before:left-2.5 before:top-3 before:bottom-3 before:w-0.5 before:bg-slate-200">
            {logs.map((log) => (
              <div key={log.id} className="relative flex items-start gap-4">
                <div className="absolute -left-6 p-1 rounded-full bg-white border border-slate-300 shadow-xs">
                  {getActionIcon(log.action)}
                </div>

                <div className="bg-slate-50/70 border border-slate-200 p-4 rounded-xl flex-1 space-y-2 text-xs">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
                    <div className="font-bold text-slate-900 text-xs">
                      {log.action.replace(/_/g, ' ')}
                    </div>
                    <span className="text-[11px] text-slate-400 font-mono">
                      {new Date(log.created_at || log.timestamp || Date.now()).toLocaleString()}
                    </span>
                  </div>

                  <div className="text-[11px] text-slate-600">
                    Actor: <strong className="text-slate-800">{log.user_name}</strong>
                    {log.entity_type && (
                      <span> • Target: <code className="bg-slate-200/60 px-1 py-0.5 rounded text-slate-700">{log.entity_type}</code></span>
                    )}
                  </div>

                  {log.details && Object.keys(log.details).length > 0 && (
                    <pre className="p-2.5 bg-navy-950 text-emerald-400 rounded-lg text-[11px] font-mono overflow-x-auto">
                      {JSON.stringify(log.details, null, 2)}
                    </pre>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
