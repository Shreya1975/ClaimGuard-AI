import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  FileText, 
  AlertTriangle, 
  CheckCircle2, 
  ShieldAlert, 
  Car, 
  Home, 
  Clock, 
  ArrowUpRight,
  TrendingUp,
  RefreshCw,
  Bot,
  Zap,
  Activity,
  Layers,
  ChevronRight,
  ShieldCheck
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  Legend 
} from 'recharts';
import { dashboardService, claimsService } from '../../services/api';
import { DashboardStats, Claim } from '../../types';

export const EmployeeDashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'high_risk' | 'review_required' | 'motor' | 'property'>('all');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [statsData, claimsData] = await Promise.all([
        dashboardService.getStatistics(),
        claimsService.list()
      ]);
      setStats(statsData);
      setClaims(claimsData);
    } catch (e) {
      console.error('Failed to load employee dashboard data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  if (loading && !stats) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Connecting to ClaimGuard AI Engine...</p>
      </div>
    );
  }

  const riskData = stats?.risk_distribution || [];
  const statusData = (stats?.claims_by_status || []).map((s: { status: string; count: number }) => ({
    name: s.status.replace('_', ' ').replace(/\b\w/g, (l: string) => l.toUpperCase()),
    count: s.count
  }));

  // Filter priority queue
  const filteredClaims = claims.filter((c) => {
    if (filter === 'high_risk') return c.risk_category === 'high';
    if (filter === 'review_required') return c.status === 'review_required' || c.status === 'escalated';
    if (filter === 'motor') return c.category === 'motor';
    if (filter === 'property') return c.category === 'property';
    return true;
  });

  const getComplexityBadge = (level?: string) => {
    switch (level?.toLowerCase()) {
      case 'high':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-rose-100 text-rose-800 border border-rose-200">High</span>;
      case 'medium':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-amber-100 text-amber-800 border border-amber-200">Medium</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-emerald-100 text-emerald-800 border border-emerald-200">Low</span>;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'submitted':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800">Submitted</span>;
      case 'investigating':
      case 'extracting':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-indigo-100 text-indigo-800">Investigating</span>;
      case 'review_required':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-100 text-amber-800">Review Required</span>;
      case 'approved_routine':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">Approved Routine</span>;
      case 'escalated':
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-rose-100 text-rose-800">SIU Escalated</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-xs font-semibold bg-slate-100 text-slate-800">{status}</span>;
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Claims Investigation Overview</h1>
          <p className="text-sm text-slate-500 mt-1">
            Real-time multi-agent verification, evidence-based risk scoring, and human adjudication workbench.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchData}
            className="p-2 text-slate-500 hover:text-slate-700 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 shadow-sm transition-colors"
            title="Refresh metrics"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <Link
            to="/employee/claims"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium text-xs shadow-sm transition-colors"
          >
            <FileText className="w-4 h-4" /> Claims Management
          </Link>
        </div>
      </div>

      {/* Metric Cards Grid (6 items) */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">Total Claims</span>
            <FileText className="w-4 h-4 text-brand-600" />
          </div>
          <div className="text-2xl font-bold text-slate-900">{stats?.total_claims || 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">All lines registered</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">Under Investigation</span>
            <Clock className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-bold text-indigo-600">{stats?.pending_investigations || 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">Multi-Agent triage</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">Review Required</span>
            <AlertTriangle className="w-4 h-4 text-amber-500" />
          </div>
          <div className="text-2xl font-bold text-amber-600">{stats?.claims_requiring_review || 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">Awaiting adjudication</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">SIU Escalated</span>
            <ShieldAlert className="w-4 h-4 text-rose-500" />
          </div>
          <div className="text-2xl font-bold text-rose-600">{stats?.escalated_claims || 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">High fraud risk flag</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">Approved Routine</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-emerald-600">{stats?.approved_claims || 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">Passed verification</div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 mb-2">
            <span className="text-xs font-medium uppercase tracking-wider">AI Agents</span>
            <Bot className="w-4 h-4 text-purple-600" />
          </div>
          <div className="text-2xl font-bold text-purple-600">5 Active</div>
          <div className="text-[11px] text-slate-400 mt-1">LangGraph Pipeline</div>
        </div>
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Distribution Chart */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Claims by Risk Tier</h2>
          <p className="text-xs text-slate-500 mb-4">Calculated across verified evidence indicators</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={riskData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {riskData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: '11px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Insurance Category Distribution Chart */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Lines of Insurance</h2>
          <p className="text-xs text-slate-500 mb-4">Distribution across Motor vs Property portfolios</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats?.category_distribution || []}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#3B82F6" radius={[6, 6, 0, 0]}>
                  {(stats?.category_distribution || []).map((entry, index) => (
                    <Cell key={`cat-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Claims by Status Distribution Chart */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-1">Workflow Pipeline Status</h2>
          <p className="text-xs text-slate-500 mb-4">Claims progression through triage stages</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statusData} layout="vertical">
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis dataKey="name" type="category" width={110} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#8B5CF6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Priority Claims Queue */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-6 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Priority Claims Queue</h2>
            <p className="text-xs text-slate-500">Claims triaged by AI agents requiring investigator attention</p>
          </div>

          {/* Quick filter tabs */}
          <div className="flex flex-wrap gap-1 bg-slate-100 p-1 rounded-lg self-start sm:self-auto text-xs">
            <button
              onClick={() => setFilter('all')}
              className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                filter === 'all' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              All ({claims.length})
            </button>
            <button
              onClick={() => setFilter('high_risk')}
              className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                filter === 'high_risk' ? 'bg-white text-rose-700 shadow-sm font-bold' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              High Risk
            </button>
            <button
              onClick={() => setFilter('review_required')}
              className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                filter === 'review_required' ? 'bg-white text-amber-700 shadow-sm font-bold' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Review Required
            </button>
            <button
              onClick={() => setFilter('motor')}
              className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                filter === 'motor' ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Motor
            </button>
            <button
              onClick={() => setFilter('property')}
              className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                filter === 'property' ? 'bg-white text-purple-700 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Property
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 border-b border-slate-100 font-semibold uppercase tracking-wider">
              <tr>
                <th className="px-6 py-3.5">Claim ID</th>
                <th className="px-6 py-3.5">Customer & Policy</th>
                <th className="px-6 py-3.5">Category</th>
                <th className="px-6 py-3.5">Claim Amount</th>
                <th className="px-6 py-3.5">Complexity</th>
                <th className="px-6 py-3.5">Risk Tier</th>
                <th className="px-6 py-3.5">Risk Score</th>
                <th className="px-6 py-3.5">Status</th>
                <th className="px-6 py-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {filteredClaims.slice(0, 10).map((c) => (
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
                          className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs ${
                            c.risk_category === 'high'
                              ? 'bg-rose-100 text-rose-700'
                              : c.risk_category === 'medium'
                              ? 'bg-amber-100 text-amber-700'
                              : 'bg-emerald-100 text-emerald-700'
                          }`}
                        >
                          {c.risk_score}
                        </div>
                        <span className="text-[11px] uppercase font-semibold text-slate-500">
                          {c.risk_category || 'N/A'}
                        </span>
                      </div>
                    ) : (
                      <span className="text-slate-400 text-xs italic">Unscored</span>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    {getStatusBadge(c.status)}
                  </td>
                  <td className="px-6 py-4 text-right space-x-2">
                    <Link
                      to={`/employee/claims/${c.id}`}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
                    >
                      Workbench
                    </Link>
                    <Link
                      to={`/employee/investigation?claimId=${c.id}`}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 text-xs font-semibold transition-colors"
                    >
                      AI Dossier <ChevronRight className="w-3.5 h-3.5" />
                    </Link>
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
