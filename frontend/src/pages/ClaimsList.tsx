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
  AlertCircle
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
          <p className="text-xs text-slate-500 mt-0.5">Comprehensive audit and triage roster for Motor and Property claims.</p>
        </div>
        <Link
          to="/submit"
          className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm"
        >
          + Ingest New Claim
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
            <option value="approved_routine">Approved Routine</option>
            <option value="escalated">Escalated</option>
            <option value="closed">Closed</option>
          </select>

          <button
            onClick={fetchClaims}
            className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-500"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Claims Roster Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50/80 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                <th className="py-3 px-4">Claim #</th>
                <th className="py-3 px-4">Policy #</th>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Claim Amount</th>
                <th className="py-3 px-4">Incident Date</th>
                <th className="py-3 px-4">Risk Evaluation</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {loading && claims.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-slate-400">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-brand-600" />
                    Loading claims roster...
                  </td>
                </tr>
              ) : claims.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-12 text-center text-slate-400">
                    <FileText className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                    No claims match the selected criteria.
                  </td>
                </tr>
              ) : (
                claims.map((claim) => (
                  <tr key={claim.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3 px-4 font-mono font-medium text-brand-700">
                      {claim.claim_number}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-500">
                      {claim.policy_number}
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-800">
                      {claim.customer_name}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium ${
                        claim.category === 'motor' ? 'bg-blue-50 text-blue-700' : 'bg-purple-50 text-purple-700'
                      }`}>
                        {claim.category === 'motor' ? <Car className="w-3 h-3" /> : <Home className="w-3 h-3" />}
                        {claim.category.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono font-medium text-slate-900">
                      INR {claim.claim_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-4 text-slate-500">
                      {claim.incident_date}
                    </td>
                    <td className="py-3 px-4">
                      {claim.risk_score !== null && claim.risk_score !== undefined ? (
                        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                          claim.risk_category === 'low' 
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' 
                            : claim.risk_category === 'medium'
                            ? 'bg-amber-50 text-amber-700 border border-amber-200'
                            : 'bg-rose-50 text-rose-700 border border-rose-200'
                        }`}>
                          {claim.risk_score}/100 ({claim.risk_category?.toUpperCase()})
                        </span>
                      ) : (
                        <span className="text-slate-400 italic">Pending</span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-flex px-2 py-0.5 rounded text-[11px] font-medium capitalize bg-slate-100 text-slate-700">
                        {claim.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Link
                          to={`/claims/${claim.id}`}
                          className="text-xs text-slate-600 hover:text-slate-900 px-2 py-1 rounded border border-slate-200 hover:bg-slate-50"
                        >
                          Details
                        </Link>
                        <Link
                          to={`/claims/${claim.id}/investigation`}
                          className="text-xs font-semibold text-brand-600 hover:text-brand-700 bg-brand-50 hover:bg-brand-100 px-2.5 py-1 rounded transition-colors"
                        >
                          AI Dossier →
                        </Link>
                      </div>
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
