import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  ShieldAlert, 
  ShieldCheck, 
  AlertTriangle, 
  RefreshCw, 
  FileText, 
  Info,
  CheckCircle2,
  TrendingUp,
  UserCheck
} from 'lucide-react';
import { claimsService, investigationService } from '../services/api';
import { Claim, RiskAssessment } from '../types';

export const RiskAssessmentView: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [riskAssessment, setRiskAssessment] = useState<RiskAssessment | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, riskData] = await Promise.all([
        claimsService.getById(id),
        investigationService.getRiskAssessment(id)
      ]);
      setClaim(claimData);
      setRiskAssessment(riskData);
    } catch (e) {
      console.error('Failed to load risk assessment:', e);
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
        <p className="text-sm">Calculating Risk Weightings...</p>
      </div>
    );
  }

  if (!claim) {
    return <div className="p-8 text-center text-slate-500">Claim not found.</div>;
  }

  const score = riskAssessment?.risk_score ?? 0;
  const category = riskAssessment?.risk_category ?? 'low';

  // Circular progress calculation
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  const getScoreColor = () => {
    if (category === 'high') return '#ef4444'; // Red
    if (category === 'medium') return '#f59e0b'; // Amber
    return '#10b981'; // Green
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
            <span className="text-xs text-slate-400">• Risk Assessment Module</span>
          </div>
          <h1 className="text-xl font-bold text-slate-900">Explainable Risk Scoring Engine</h1>
          <p className="text-xs text-slate-500 mt-0.5">Objective, deterministic rule weighting with human-interpretable factors</p>
        </div>

        <Link
          to={`/claims/${id}/review`}
          className="flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm"
        >
          <UserCheck className="w-4 h-4" />
          Conduct Human Officer Review →
        </Link>
      </div>

      {/* Sub Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs font-medium">
        <Link to={`/claims/${id}`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Overview & Documents</Link>
        <Link to={`/claims/${id}/investigation`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">AI Investigation Dossier</Link>
        <Link to={`/claims/${id}/risk`} className="px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold">Risk Assessment</Link>
        <Link to={`/claims/${id}/review`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Human Officer Review</Link>
        <Link to={`/claims/${id}/audit`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Audit History</Link>
      </div>

      {/* Score Overview Card */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Gauge Card */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col items-center justify-center text-center">
          <div className="relative w-44 h-44 flex items-center justify-center">
            <svg className="w-full h-full transform -rotate-90" viewBox="0 0 160 160">
              <circle
                cx="80"
                cy="80"
                r={radius}
                className="text-slate-100"
                strokeWidth="12"
                stroke="currentColor"
                fill="transparent"
              />
              <circle
                cx="80"
                cy="80"
                r={radius}
                stroke={getScoreColor()}
                strokeWidth="12"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: 'stroke-dashoffset 0.8s ease' }}
              />
            </svg>
            <div className="absolute flex flex-col items-center justify-center">
              <span className="text-3xl font-extrabold text-slate-900 font-mono">{score}</span>
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">/ 100</span>
            </div>
          </div>

          <div className="mt-4">
            <span className={`inline-flex px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
              category === 'high'
                ? 'bg-rose-100 text-rose-800 border border-rose-200'
                : category === 'medium'
                ? 'bg-amber-100 text-amber-800 border border-amber-200'
                : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
            }`}>
              {category} Risk Tier
            </span>
          </div>
        </div>

        {/* Narrative & Thresholds Card */}
        <div className="md:col-span-2 bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between space-y-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider mb-2">
              Explainable Risk Synthesis (Agent 4)
            </h2>
            <p className="text-xs text-slate-700 bg-slate-50 p-3.5 rounded-lg border border-slate-200/80 leading-relaxed">
              {riskAssessment?.explanation || "Assessment pending multi-agent investigation execution."}
            </p>
          </div>

          {/* Threshold Bands */}
          <div className="grid grid-cols-3 gap-3 pt-2 text-xs">
            <div className={`p-2.5 rounded-lg border ${category === 'low' ? 'bg-emerald-50/70 border-emerald-300 ring-1 ring-emerald-300' : 'bg-slate-50 border-slate-200'}`}>
              <div className="font-bold text-emerald-700">0 – 30 Low Risk</div>
              <p className="text-[11px] text-slate-500 mt-0.5">Routine claim review</p>
            </div>
            <div className={`p-2.5 rounded-lg border ${category === 'medium' ? 'bg-amber-50/70 border-amber-300 ring-1 ring-amber-300' : 'bg-slate-50 border-slate-200'}`}>
              <div className="font-bold text-amber-700">31 – 60 Medium Risk</div>
              <p className="text-[11px] text-slate-500 mt-0.5">Additional verification required</p>
            </div>
            <div className={`p-2.5 rounded-lg border ${category === 'high' ? 'bg-rose-50/70 border-rose-300 ring-1 ring-rose-300' : 'bg-slate-50 border-slate-200'}`}>
              <div className="font-bold text-rose-700">61 – 100 High Risk</div>
              <p className="text-[11px] text-slate-500 mt-0.5">Refer to SIU for detailed investigation</p>
            </div>
          </div>

          {riskAssessment && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 text-xs">
              <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-[10px] text-slate-400 uppercase">Amount Ratio</div>
                <div className="font-mono font-bold text-slate-900">
                  {riskAssessment.amount_ratio != null ? `${riskAssessment.amount_ratio.toFixed(2)}x` : 'N/A'}
                </div>
              </div>
              <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-[10px] text-slate-400 uppercase">Submission Delay</div>
                <div className="font-mono font-bold text-slate-900">
                  {riskAssessment.submission_delay_days != null ? `${riskAssessment.submission_delay_days} days` : 'N/A'}
                </div>
              </div>
              <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-[10px] text-slate-400 uppercase">Completeness</div>
                <div className={`font-bold ${riskAssessment.assessment_complete ? 'text-emerald-700' : 'text-amber-700'}`}>
                  {riskAssessment.assessment_complete ? 'Complete' : 'Incomplete'}
                </div>
              </div>
              <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-[10px] text-slate-400 uppercase">Human Review</div>
                <div className={`font-bold ${riskAssessment.human_review_required ? 'text-rose-700' : 'text-emerald-700'}`}>
                  {riskAssessment.human_review_required ? 'Required' : 'Routine'}
                </div>
              </div>
            </div>
          )}

          <div className="flex items-start gap-2 p-3 bg-blue-50/60 rounded-lg border border-blue-200/60 text-[11px] text-blue-900">
            <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
            <span>
              <strong>Regulatory Governance:</strong> This score represents illustrative documentary consistency and rule weighting. It does NOT constitute an actuarial fraud probability or an automated claim rejection.
            </span>
          </div>
        </div>
      </div>

      {/* Weighted Indicator Breakdown Table */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              Weighted Component Score Breakdown
            </h2>
            <p className="text-xs text-slate-500">Transparent point attribution for each evaluated condition</p>
          </div>
          <span className="text-xs text-slate-500 font-mono">
            Total Points: {score}/100
          </span>
        </div>

        {!riskAssessment?.factor_breakdown?.length ? (
          riskAssessment && (!riskAssessment.assessment_complete || riskAssessment.human_review_required) ? (
            <div className="py-6 text-center text-amber-700 text-xs">
              <AlertTriangle className="w-8 h-8 text-amber-500 mx-auto mb-2" />
              Manual verification required due to incomplete evidence or unresolved review flags.
            </div>
          ) : (
            <div className="py-8 text-center text-slate-400 text-xs">
              <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
              No weighted risk points applied across verified documentary checks.
            </div>
          )
        ) : (
          <div className="divide-y divide-slate-100">
            {riskAssessment.factor_breakdown.map((fac, idx) => (
              <div key={idx} className="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 text-xs">
                <div className="space-y-1 max-w-2xl">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-800">{fac.factor || fac.rule}</span>
                    <span className={`inline-flex px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                      fac.severity.toLowerCase() === 'high' ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'
                    }`}>
                      {fac.severity}
                    </span>
                  </div>
                  <p className="text-slate-600 leading-normal">{fac.explanation || fac.reason}</p>
                </div>

                <div className="shrink-0 flex items-center gap-2">
                  <div className="text-right">
                    <div className="font-mono text-sm font-bold text-rose-600">+{fac.points} pts</div>
                    <div className="text-[10px] text-slate-400">Max: {fac.max_points}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
