import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  Search, 
  Filter, 
  Car, 
  Home, 
  ArrowUpRight, 
  RefreshCw, 
  FileText,
  AlertCircle,
  Zap,
  Activity,
  Bot,
  UserCheck,
  ChevronRight,
  ShieldAlert
} from 'lucide-react';
import { claimsService } from '../../services/api';
import { Claim } from '../../types';

export const EmployeeClaimsManagement: React.FC = () => {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [status, setStatus] = useState('');
  const [complexity, setComplexity] = useState('');

  const fetchClaims = async () => {
    try {
      setLoading(true);
      const data = await claimsService.list({
        search: search || undefined,
        category: category || undefined,
        status: status || undefined
      });
      setClaims(data);
    } catch (e) {
      console.error('Failed to fetch claims:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClaims();
  }, [category, status]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchClaims();
  };

  const filteredClaims = claims.filter((c) => {
    if (complexity && c.complexity_level?.toLowerCase() !== complexity.toLowerCase()) {
      return false;
    }
    return true;
  });

  const getComplexityBadge = (level?: string) => {
    switch (level?.toLowerCase()) {
      case 'high':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-rose-100 text-rose-800 border border-rose-200">High Complexity</span>;
      case 'medium':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-amber-100 text-amber-800 border border-amber-200">Medium</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-emerald-100 text-emerald-800 border border-emerald-200">Low (Routine)</span>;
    }
  };

  const getStatusBadge = (claimStatus: string) => {
    switch (claimStatus) {
      case 'submitted':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-800">Submitted</span>;
      case 'extracting':
      case 'investigating':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-800">Investigating</span>;
      case 'review_required':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800">Review Required</span>;
      case 'info_requested':
      case 'documents_required':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-800">Info Requested</span>;
      case 'approved_routine':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">Approved Routine</span>;
      case 'escalated':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-purple-100 text-purple-800">SIU Escalated</span>;
      case 'closed':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800">Closed</span>;
      default:
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800">{claimStatus}</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Claims Management Workbench</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Enterprise FNOL triage, complexity classification, multi-agent AI results, and fraud detection.
          </p>
        </div>
        <button
          onClick={fetchClaims}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 rounded-lg shadow-sm transition-colors self-start sm:self-auto"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Roster
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col lg:flex-row items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="relative w-full lg:w-96">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by customer, claim #, or policy #..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:bg-white focus:border-brand-500"
          />
        </form>

        <div className="flex flex-wrap items-center gap-2 w-full lg:w-auto">
          <div className="flex items-center gap-1.5 text-xs text-slate-500 shrink-0">
            <Filter className="w-3.5 h-3.5" /> Filters:
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="text-xs py-1.5 px-2.5 border border-slate-200 rounded-lg bg-slate-50 text-slate-700 focus:outline-none"
          >
            <option value="">All Lines</option>
            <option value="motor">Motor Insurance</option>
            <option value="property">Property Insurance</option>
          </select>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="text-xs py-1.5 px-2.5 border border-slate-200 rounded-lg bg-slate-50 text-slate-700 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="submitted">Submitted</option>
            <option value="investigating">Investigating</option>
            <option value="review_required">Review Required</option>
            <option value="info_requested">Info Requested</option>
            <option value="approved_routine">Approved Routine</option>
            <option value="escalated">SIU Escalated</option>
            <option value="closed">Closed</option>
          </select>

          <select
            value={complexity}
            onChange={(e) => setComplexity(e.target.value)}
            className="text-xs py-1.5 px-2.5 border border-slate-200 rounded-lg bg-slate-50 text-slate-700 focus:outline-none"
          >
            <option value="">All Complexities</option>
            <option value="low">Low Complexity</option>
            <option value="medium">Medium Complexity</option>
            <option value="high">High Complexity</option>
          </select>
        </div>
      </div>

      {/* Claims Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="flex flex-col items-center justify-center h-64 gap-3 text-slate-400">
            <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
            <p className="text-xs font-mono">Loading claim roster...</p>
          </div>
        ) : filteredClaims.length === 0 ? (
          <div className="py-16 text-center text-slate-500">
            <FileText className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-semibold text-slate-700">No claims match the selected criteria</p>
            <p className="text-xs text-slate-400 mt-1">Try clearing filters or search parameters.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
                <tr>
                  <th className="px-6 py-3.5">Claim ID</th>
                  <th className="px-6 py-3.5">Customer & Policy</th>
                  <th className="px-6 py-3.5">Category</th>
                  <th className="px-6 py-3.5">Incident Date</th>
                  <th className="px-6 py-3.5">Amount</th>
                  <th className="px-6 py-3.5">Complexity</th>
                  <th className="px-6 py-3.5">Risk Tier</th>
                  <th className="px-6 py-3.5">Risk Score</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {filteredClaims.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-6 py-4 font-mono font-bold text-brand-700">
                      {c.claim_number}
                    </td>
                    <td className="px-6 py-4">
                      <div className="font-semibold text-slate-900">{c.customer_name}</div>
                      <div className="text-[11px] font-mono text-slate-400">{c.policy_number}</div>
                    </td>
                    <td className="px-6 py-4 capitalize">
                      <span className="inline-flex items-center gap-1.5 font-medium">
                        {c.category === 'motor' ? <Car className="w-3.5 h-3.5 text-blue-500" /> : <Home className="w-3.5 h-3.5 text-purple-500" />}
                        {c.category}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-slate-600">
                      {c.incident_date}
                    </td>
                    <td className="px-6 py-4 font-semibold text-slate-900">
                      ₹{c.claim_amount?.toLocaleString() || 'N/A'}
                    </td>
                    <td className="px-6 py-4">
                      {getComplexityBadge(c.complexity_level)}
                    </td>
                    <td className="px-6 py-4">
                      {c.risk_category ? (
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${
                          c.risk_category === 'high'
                            ? 'bg-rose-100 text-rose-800 border-rose-200'
                            : c.risk_category === 'medium'
                            ? 'bg-amber-100 text-amber-800 border-amber-200'
                            : 'bg-emerald-100 text-emerald-800 border-emerald-200'
                        }`}>
                          {c.risk_level || c.risk_category}
                        </span>
                      ) : (
                        <span className="text-slate-400 text-[11px]">Pending</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {c.risk_score !== null && c.risk_score !== undefined ? (
                        <div className="flex items-center gap-2">
                          <div
                            className={`w-6 h-6 rounded-full flex items-center justify-center font-bold text-xs ${
                              c.risk_category === 'high'
                                ? 'bg-rose-100 text-rose-700'
                                : c.risk_category === 'medium'
                                ? 'bg-amber-100 text-amber-700'
                                : 'bg-emerald-100 text-emerald-700'
                            }`}
                          >
                            {c.risk_score}
                          </div>
                          <span className="text-[10px] uppercase font-bold text-slate-500">
                            {c.risk_category}
                          </span>
                        </div>
                      ) : (
                        <span className="text-slate-400 text-xs italic">Unscored</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {getStatusBadge(c.status)}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/employee/claims/${c.id}`}
                          className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs transition-colors"
                          title="Open Comprehensive Claim Workbench"
                        >
                          Workbench
                        </Link>
                        <Link
                          to={`/employee/investigation?claimId=${c.id}`}
                          className="px-2 py-1 rounded bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold text-xs transition-colors"
                          title="Run / View AI Investigation"
                        >
                          <Bot className="w-3.5 h-3.5 inline" /> AI
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
