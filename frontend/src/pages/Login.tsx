import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  Shield,
  Lock,
  Mail,
  ArrowRight,
  AlertCircle,
  Info,
  User,
  ShieldAlert,
  Settings,
  Sparkles
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const Login: React.FC = () => {
  const [email, setEmail] = useState('customer@claimguard.ai');
  const [password, setPassword] = useState('Customer@123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleLoginSubmit = async (loginEmail?: string, loginPassword?: string) => {
    const eMail = loginEmail || email;
    const pwd = loginPassword || password;
    setError('');
    setLoading(true);
    try {
      await login(eMail, pwd);
      const savedUserStr = localStorage.getItem('claimguard_user');
      const savedUser = savedUserStr ? JSON.parse(savedUserStr) : null;
      if (savedUser?.role === 'customer') {
        navigate('/customer/dashboard');
      } else {
        navigate('/employee/dashboard');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Authentication failed. Please check credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleLoginSubmit();
  };

  const handleQuickLogin = (roleEmail: string, rolePwd: string) => {
    setEmail(roleEmail);
    setPassword(rolePwd);
    handleLoginSubmit(roleEmail, rolePwd);
  };

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col justify-center py-12 sm:px-6 lg:px-8 text-slate-100">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="inline-flex w-14 h-14 rounded-2xl bg-gradient-to-tr from-brand-600 to-blue-500 items-center justify-center shadow-lg shadow-brand-900/50 mb-4">
          <Shield className="w-8 h-8 text-white" />
        </div>
        <h2 className="text-3xl font-extrabold tracking-tight text-white">ClaimGuard AI</h2>
        <p className="mt-2 text-sm text-slate-400">
          Dual-Portal Insurance Intelligence & Investigation Platform
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4">
        <div className="bg-navy-900 py-8 px-6 shadow-2xl rounded-2xl border border-navy-800 sm:px-10">
          {error && (
            <div className="mb-6 p-3 rounded-lg bg-rose-950/70 border border-rose-800/80 text-rose-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div>
              <label className="block text-xs font-medium text-slate-300 uppercase tracking-wider mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 bg-navy-950 border border-slate-700 rounded-lg text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                  placeholder="name@example.com"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 uppercase tracking-wider mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-3 py-2.5 bg-navy-950 border border-slate-700 rounded-lg text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500"
                  placeholder="••••••••"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-medium text-sm transition-all shadow-md shadow-brand-900/30 disabled:opacity-60"
            >
              {loading ? 'Authenticating...' : 'Sign In to Portal'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* Quick Demo Personas Selector */}
          <div className="mt-6 pt-5 border-t border-navy-800 text-xs text-slate-400">
            <div className="flex items-center justify-between font-semibold text-brand-300 mb-2.5">
              <span className="flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-amber-400" /> One-Click Demo Personas:
              </span>
              <span className="text-[10px] text-slate-500">Auto-routes to portal</span>
            </div>

            <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
              <button
                type="button"
                onClick={() => handleQuickLogin('customer@claimguard.ai', 'Customer@123')}
                className="p-2 rounded-lg bg-navy-950 border border-blue-900/40 hover:border-blue-500 text-left transition-all group"
              >
                <div className="text-blue-400 font-bold font-sans flex items-center gap-1">
                  <User className="w-3 h-3" /> Customer Portal
                </div>
                <div className="text-[10px] text-slate-400 truncate">Rajesh Kumar</div>
              </button>

              <button
                type="button"
                onClick={() => handleQuickLogin('officer@claimguard.ai', 'Officer@123')}
                className="p-2 rounded-lg bg-navy-950 border border-emerald-900/40 hover:border-emerald-500 text-left transition-all group"
              >
                <div className="text-emerald-400 font-bold font-sans flex items-center gap-1">
                  <Shield className="w-3 h-3" /> Claims Officer
                </div>
                <div className="text-[10px] text-slate-400 truncate">Sarah Jenkins</div>
              </button>




            </div>
          </div>

          <div className="mt-6 text-center text-xs text-slate-400">
            Don't have an account?{' '}
            <Link to="/register" className="text-brand-400 hover:text-brand-300 font-medium">
              Register here
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
