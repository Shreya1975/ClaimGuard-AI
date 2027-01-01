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
  Activity
} from 'lucide-react';
import { claimsService } from '../services/api';
import { Claim } from '../types';

export const ClaimsList: React.FC = () => {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [status, setStatus] = useState('');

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

  return (
    <div className="space-y-6">
      {/* Page Title & Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Insurance Claims Directory</h1>
          <p className="text-xs text-slate-500 mt-0.5">Comprehensive FNOL audit, evidence verification, and risk assessment roster.</p>
        </div>
        <Link
          to="/submit"
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm"
        >
          + Submit New FNOL Claim
        </Link>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row items-center justify-between gap-3">
        <form onSubmit={handleSearchSubmit} className="relative w-full md:w-96">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search by customer, claim #, or policy #..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:bg-white focus:border-brand-500"
          />
        </form>

        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="flex items-center gap-2 text-xs text-slate-500 shrink-0">
            <Filter className="w-3.5 h-3.5" /> Filter:
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="text-xs py-1.5 px-2.5 border border-slate-200 rounded-lg bg-slate-50 text-slate-700"
          >
            <option value="">All Categories</option>
            <option value="motor">Motor Insurance</option>
            <option value="property">Property Insurance</option>
          </select>

          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="text-xs py-1.5 px-2.5 border border-slate-200 rounded-lg bg-slate-50 text-slate-700"
          >
            <option value="">All Statuses</option>
            <option value="submitted">Submitted</option>
            <option value="investigating">Investigating</option>
            <option value="review_required">Review Required</option>
            <option value="approved_routine">Approved (Routine)</option>
            <option value="escalated">Escalated (SIU)</option>
            <option value="closed">Closed</option>
          </select>

          <button
            onClick={fetchClaims}
            className="p-1.5 text-slate-400 hover:text-slate-600 border border-slate-200 rounded-lg"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Claims Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                <th className="py-3 px-4">Claim ID</th>
                <th className="py-3 px-4">Line & Customer</th>
                <th className="py-3 px-4">Policy #</th>
                <th className="py-3 px-4">Incident Date</th>
                <th className="py-3 px-4">Claim Amount</th>
                <th className="py-3 px-4">Complexity</th>
                <th className="py-3 px-4">Risk Tier</th>
                <th className="py-3 px-4">Risk Score</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-slate-400">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-brand-600" />
                    Fetching insurance claims...
                  </td>
                </tr>
              ) : claims.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center text-slate-400">
                    No claims matched your search criteria.
                  </td>
                </tr>
              ) : (
                claims.map((claim) => (
                  <tr key={claim.id} className="hover:bg-slate-50/70 transition-colors">
                    {/* Claim ID */}
                    <td className="py-3 px-4 font-mono font-semibold text-slate-900">
                      <Link to={`/claims/${claim.id}`} className="hover:text-brand-600 transition-colors">
                        {claim.claim_number}
                      </Link>
                    </td>

                    {/* Customer & Category */}
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className={`p-1 rounded shrink-0 ${claim.category === 'motor' ? 'bg-brand-50 text-brand-600' : 'bg-indigo-50 text-indigo-600'}`}>
                          {claim.category === 'motor' ? <Car className="w-3.5 h-3.5" /> : <Home className="w-3.5 h-3.5" />}
                        </div>
                        <div className="font-semibold text-slate-900 truncate max-w-[140px]">{claim.customer_name}</div>
                      </div>
                    </td>

                    {/* Policy */}
                    <td className="py-3 px-4 font-mono text-slate-600">
                      {claim.policy_number}
                    </td>

                    {/* Incident Date */}
                    <td className="py-3 px-4 text-slate-500 whitespace-nowrap">
                      {claim.incident_date}
                    </td>

                    {/* Claim Amount */}
                    <td className="py-3 px-4 font-mono font-medium text-slate-900">
                      INR {claim.claim_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    </td>

                    {/* Complexity Level */}
                    <td className="py-3 px-4">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                        claim.complexity_level === 'high'
                          ? 'bg-purple-100 text-purple-800 border border-purple-200'
                          : claim.complexity_level === 'medium'
                          ? 'bg-blue-100 text-blue-800 border border-blue-200'
                          : 'bg-slate-100 text-slate-700'
                      }`}>
                        {claim.complexity_level || 'low'}
                      </span>
                    </td>

                    {/* Risk Tier Badge */}
                    <td className="py-3 px-4">
                      {claim.risk_category ? (
                        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold uppercase border ${
                          claim.risk_category === 'high'
                            ? 'bg-rose-100 text-rose-800 border-rose-200'
                            : claim.risk_category === 'medium'
                            ? 'bg-amber-100 text-amber-800 border-amber-200'
                            : 'bg-emerald-100 text-emerald-800 border-emerald-200'
                        }`}>
                          {claim.risk_level || claim.risk_category}
                        </span>
                      ) : (
                        <span className="text-[11px] text-slate-400">Pending</span>
                      )}
                    </td>

                    {/* Risk Score */}
                    <td className="py-3 px-4">
                      {claim.risk_score !== null && claim.risk_score !== undefined ? (
                        <div className="flex items-center gap-1.5">
                          <span className={`w-2 h-2 rounded-full ${
                            claim.risk_category === 'high' ? 'bg-rose-500' :
                            claim.risk_category === 'medium' ? 'bg-amber-500' : 'bg-emerald-500'
                          }`} />
                          <span className="font-mono font-bold text-slate-800">{claim.risk_score}/100</span>
                        </div>
                      ) : (
                        <span className="text-slate-400 italic">Not evaluated</span>
                      )}
                    </td>

                    {/* Status */}
                    <td className="py-3 px-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-medium capitalize ${
                        claim.status === 'review_required' ? 'bg-amber-50 text-amber-700 border border-amber-200' :
                        claim.status === 'approved_routine' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' :
                        claim.status === 'escalated' ? 'bg-purple-50 text-purple-700 border border-purple-200' :
                        claim.status === 'investigating' ? 'bg-blue-50 text-blue-700 border border-blue-200' :
                        'bg-slate-100 text-slate-700'
                      }`}>
                        {claim.status.replace('_', ' ')}
                      </span>
                    </td>

                    {/* Action */}
                    <td className="py-3 px-4 text-right">
                      <Link
                        to={`/claims/${claim.id}`}
                        className="inline-flex items-center gap-1 text-brand-600 hover:text-brand-800 font-semibold transition-colors"
                      >
                        Inspect Dossier
                        <ArrowUpRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
