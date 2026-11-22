import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  FileText, 
  Search, 
  Filter, 
  Car, 
  Home, 
  Clock, 
  CheckCircle2, 
  AlertCircle,
  ChevronRight,
  RefreshCw,
  PlusCircle,
  FilePlus
} from 'lucide-react';
import { claimsService } from '../../services/api';
import { Claim } from '../../types';

export const CustomerClaimsList: React.FC = () => {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const fetchClaims = async () => {
    try {
      setLoading(true);
      const data = await claimsService.list();
      setClaims(data);
    } catch (e) {
      console.error('Failed to load customer claims:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClaims();
  }, []);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'submitted':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 border border-blue-200">Submitted</span>;
      case 'extracting':
      case 'investigating':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-800 border border-indigo-200">In Verification</span>;
      case 'review_required':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">Under Review</span>;
      case 'info_requested':
      case 'documents_required':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-800 border border-rose-200 animate-pulse">Action Required</span>;
      case 'approved_routine':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">Approved</span>;
      case 'escalated':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-purple-100 text-purple-800 border border-purple-200">Specialist Review</span>;
      case 'closed':
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800 border border-slate-200">Settled & Closed</span>;
      default:
        return <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800">{status}</span>;
    }
  };

  // Filtered claims
  const filteredClaims = claims.filter((c) => {
    const matchesSearch = 
      c.claim_number.toLowerCase().includes(search.toLowerCase()) ||
      c.policy_number.toLowerCase().includes(search.toLowerCase()) ||
      (c.customer_name && c.customer_name.toLowerCase().includes(search.toLowerCase()));

    const matchesCategory = categoryFilter === 'all' || c.category === categoryFilter;

    let matchesStatus = true;
    if (statusFilter === 'in_progress') {
      matchesStatus = ['submitted', 'extracting', 'investigating', 'review_required'].includes(c.status);
    } else if (statusFilter === 'action_required') {
      matchesStatus = ['info_requested', 'documents_required'].includes(c.status);
    } else if (statusFilter === 'approved') {
      matchesStatus = c.status === 'approved_routine';
    } else if (statusFilter === 'closed') {
      matchesStatus = c.status === 'closed';
    }

    return matchesSearch && matchesCategory && matchesStatus;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">My Insurance Claims</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            View all claims registered under your policyholder profile, track status, and upload requested items.
          </p>
        </div>
        <Link
          to="/customer/submit"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white font-semibold text-xs shadow-md shadow-brand-500/20 transition-all self-start sm:self-auto"
        >
          <FilePlus className="w-4 h-4" /> Submit New Claim
        </Link>
      </div>

      {/* Search and Filters Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Claim ID or Policy Number..."
            className="w-full pl-10 pr-3.5 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
          />
        </div>

        <div className="flex gap-2">
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 focus:outline-none focus:border-brand-500"
          >
            <option value="all">All Lines</option>
            <option value="motor">Motor Insurance</option>
            <option value="property">Property Insurance</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 focus:outline-none focus:border-brand-500"
          >
            <option value="all">All Statuses</option>
            <option value="in_progress">In Progress</option>
            <option value="action_required">Action Required</option>
            <option value="approved">Approved</option>
            <option value="closed">Closed</option>
          </select>
        </div>
      </div>

      {/* Claims List Table / Empty State */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="flex flex-col items-center justify-center h-64 gap-2 text-slate-400">
            <RefreshCw className="w-7 h-7 animate-spin text-brand-600" />
            <p className="text-xs">Loading your claims...</p>
          </div>
        ) : filteredClaims.length === 0 ? (
          <div className="py-16 px-6 text-center text-slate-500">
            <FileText className="w-12 h-12 mx-auto text-slate-300 mb-3" />
            <h3 className="text-sm font-bold text-slate-700">No claims match your filters</h3>
            <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
              If you recently submitted a claim, please allow a moment for confirmation or submit a new FNOL.
            </p>
            <Link
              to="/customer/submit"
              className="inline-flex items-center gap-1.5 mt-4 px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-500 transition-colors"
            >
              <FilePlus className="w-4 h-4" /> Submit Claim
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
                <tr>
                  <th className="px-6 py-3.5">Claim ID</th>
                  <th className="px-6 py-3.5">Policy Number</th>
                  <th className="px-6 py-3.5">Category</th>
                  <th className="px-6 py-3.5">Incident Date</th>
                  <th className="px-6 py-3.5">Claim Amount</th>
                  <th className="px-6 py-3.5">Status</th>
                  <th className="px-6 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {filteredClaims.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-6 py-4 font-mono font-bold text-brand-700">
                      {c.claim_number}
                    </td>
                    <td className="px-6 py-4 font-mono text-slate-600">
                      {c.policy_number}
                    </td>
                    <td className="px-6 py-4 capitalize">
                      <span className="inline-flex items-center gap-1.5 font-medium">
                        {c.category === 'motor' ? (
                          <Car className="w-3.5 h-3.5 text-blue-500" />
                        ) : (
                          <Home className="w-3.5 h-3.5 text-purple-500" />
                        )}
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
                      {getStatusBadge(c.status)}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <Link
                        to={`/customer/claims/${c.id}`}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 text-xs font-semibold transition-colors"
                      >
                        Track Progress <ChevronRight className="w-3.5 h-3.5" />
                      </Link>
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
