import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  FilePlus, 
  FileText, 
  UploadCloud, 
  Clock, 
  CheckCircle2, 
  AlertCircle, 
  ArrowRight,
  ShieldCheck,
  PhoneCall,
  RefreshCw,
  Car,
  Home,
  HelpCircle,
  ChevronRight
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { dashboardService } from '../../services/api';
import { CustomerDashboardStats } from '../../types';

export const CustomerDashboard: React.FC = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState<CustomerDashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchStats = async () => {
    try {
      setLoading(true);
      const data = await dashboardService.getCustomerStatistics();
      setStats(data);
    } catch (e) {
      console.error('Failed to load customer statistics:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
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

  if (loading && !stats) {
    return (
      <div className="flex flex-col items-center justify-center h-80 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Retrieving your policyholder records...</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Welcome Hero Banner */}
      <div className="bg-gradient-to-r from-brand-900 via-brand-800 to-blue-900 rounded-2xl p-6 sm:p-8 text-white shadow-xl shadow-brand-900/10 relative overflow-hidden">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-sm border border-white/20 text-xs font-medium text-brand-100 mb-3">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Policyholder Self-Service Hub</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Welcome back, {user?.full_name || stats?.customer_name || 'Valued Policyholder'}
          </h1>
          <p className="mt-2 text-sm sm:text-base text-brand-100 leading-relaxed">
            Report an incident through First Notice of Loss (FNOL), upload required evidence, track processing stages, and receive rapid claim settlements.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/customer/submit"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-brand-900 font-semibold text-sm hover:bg-brand-50 transition-all shadow-md shadow-black/10"
            >
              <FilePlus className="w-4 h-4 text-brand-600" />
              Submit New Claim
            </Link>
            <Link
              to="/customer/claims"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white font-medium text-sm transition-all border border-white/20"
            >
              <FileText className="w-4 h-4" />
              View My Claims
            </Link>
          </div>
        </div>

        {/* Decorative background watermark */}
        <div className="absolute right-[-20px] bottom-[-20px] opacity-10 pointer-events-none">
          <ShieldCheck className="w-72 h-72 text-white" />
        </div>
      </div>

      {/* Summary Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Total Claims</span>
            <div className="w-9 h-9 rounded-lg bg-blue-50 text-brand-600 flex items-center justify-center">
              <FileText className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-bold text-slate-900">{stats?.total_claims || 0}</div>
          <p className="text-xs text-slate-500 mt-1">Submitted in your account</p>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">In Progress</span>
            <div className="w-9 h-9 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <Clock className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-bold text-slate-900">{stats?.in_progress || 0}</div>
          <p className="text-xs text-slate-500 mt-1">Under officer review</p>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Approved</span>
            <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-bold text-emerald-600">{stats?.approved || 0}</div>
          <p className="text-xs text-slate-500 mt-1">Settled or ready to pay</p>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Action Needed</span>
            <div className="w-9 h-9 rounded-lg bg-rose-50 text-rose-600 flex items-center justify-center">
              <AlertCircle className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 text-2xl font-bold text-rose-600">{stats?.action_required || 0}</div>
          <p className="text-xs text-slate-500 mt-1">Pending document upload</p>
        </div>
      </div>

      {/* Action Required Alert Box (if any claims require action) */}
      {(stats?.action_required || 0) > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 sm:p-5 flex items-start gap-4">
          <AlertCircle className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
          <div className="flex-1">
            <h3 className="text-sm font-bold text-amber-900">Additional Information Requested</h3>
            <p className="text-xs text-amber-800 mt-0.5">
              An insurance officer has requested additional documentation to proceed with your claim assessment. Please upload the requested files to expedite approval.
            </p>
            <Link
              to="/customer/claims"
              className="inline-flex items-center gap-1.5 mt-2.5 text-xs font-bold text-amber-900 hover:text-amber-950 underline"
            >
              Review Requested Documents <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      )}

      {/* Recent Claims Section */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">Your Recent Claims</h2>
            <p className="text-xs text-slate-500">Real-time status updates on submitted claims</p>
          </div>
          <Link
            to="/customer/claims"
            className="text-xs font-semibold text-brand-600 hover:text-brand-700 flex items-center gap-1"
          >
            All Claims <ChevronRight className="w-4 h-4" />
          </Link>
        </div>

        {(!stats?.recent_claims || stats.recent_claims.length === 0) ? (
          <div className="py-12 px-6 text-center text-slate-500">
            <FileText className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="text-sm font-medium text-slate-700">No insurance claims submitted yet</p>
            <p className="text-xs text-slate-400 mt-1">Submit your First Notice of Loss to begin a claim.</p>
            <Link
              to="/customer/submit"
              className="inline-flex items-center gap-1.5 mt-4 px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold hover:bg-brand-500 transition-colors"
            >
              <FilePlus className="w-3.5 h-3.5" /> Submit First Claim
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
                <tr>
                  <th className="px-6 py-3">Claim ID</th>
                  <th className="px-6 py-3">Category</th>
                  <th className="px-6 py-3">Incident Date</th>
                  <th className="px-6 py-3">Claim Amount</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {stats.recent_claims.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-6 py-3.5 font-mono font-bold text-brand-700">
                      {c.claim_number}
                    </td>
                    <td className="px-6 py-3.5 capitalize">
                      <span className="inline-flex items-center gap-1.5 font-medium">
                        {c.category === 'motor' ? <Car className="w-3.5 h-3.5 text-blue-500" /> : <Home className="w-3.5 h-3.5 text-purple-500" />}
                        {c.category} Insurance
                      </span>
                    </td>
                    <td className="px-6 py-3.5 text-slate-600">
                      {c.incident_date}
                    </td>
                    <td className="px-6 py-3.5 font-semibold text-slate-900">
                      ₹{c.claim_amount?.toLocaleString() || 'N/A'}
                    </td>
                    <td className="px-6 py-3.5">
                      {getStatusBadge(c.status)}
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      <Link
                        to={`/customer/claims/${c.id}`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-800"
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

      {/* 4-Step Claim Process Explainer */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-6 flex items-center gap-2">
          <HelpCircle className="w-4 h-4 text-brand-600" /> What Happens After You Submit a Claim?
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 relative">
          <div className="flex flex-col items-start p-4 rounded-xl bg-slate-50 border border-slate-100">
            <div className="w-8 h-8 rounded-lg bg-blue-100 text-brand-700 font-bold flex items-center justify-center text-sm mb-3">
              1
            </div>
            <h3 className="text-sm font-bold text-slate-900">1. Instant Intake (FNOL)</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Your incident details and uploaded documents are registered with a unique claim tracking ID.
            </p>
          </div>

          <div className="flex flex-col items-start p-4 rounded-xl bg-slate-50 border border-slate-100">
            <div className="w-8 h-8 rounded-lg bg-indigo-100 text-indigo-700 font-bold flex items-center justify-center text-sm mb-3">
              2
            </div>
            <h3 className="text-sm font-bold text-slate-900">2. Document Verification</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Our automated system cross-checks your RC/deed, repair estimate, and dates to verify document completeness.
            </p>
          </div>

          <div className="flex flex-col items-start p-4 rounded-xl bg-slate-50 border border-slate-100">
            <div className="w-8 h-8 rounded-lg bg-purple-100 text-purple-700 font-bold flex items-center justify-center text-sm mb-3">
              3
            </div>
            <h3 className="text-sm font-bold text-slate-900">3. Officer Assessment</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              A certified insurance officer reviews all evidence, approves routine items, or requests missing invoices.
            </p>
          </div>

          <div className="flex flex-col items-start p-4 rounded-xl bg-slate-50 border border-slate-100">
            <div className="w-8 h-8 rounded-lg bg-emerald-100 text-emerald-700 font-bold flex items-center justify-center text-sm mb-3">
              4
            </div>
            <h3 className="text-sm font-bold text-slate-900">4. Settlement & Payout</h3>
            <p className="text-xs text-slate-500 mt-1 leading-relaxed">
              Upon approval, settlement confirmation and payout authorization are delivered directly to your profile.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
