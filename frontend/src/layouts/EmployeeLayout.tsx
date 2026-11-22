import React from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { 
  Shield, 
  LayoutDashboard, 
  FileText, 
  Bot, 
  UserCheck, 
  LogOut,
  Car,
  Home,
  Cpu
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const EmployeeLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [
    { to: '/employee/dashboard', label: 'Employee Dashboard', icon: LayoutDashboard },
    { to: '/employee/claims', label: 'Claims Management', icon: FileText },
    { to: '/employee/investigation', label: 'AI Investigation', icon: Bot },
    { to: '/employee/review-audit', label: 'Review & Audit', icon: UserCheck },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-slate-100 text-slate-900">
      {/* Top Bar */}
      <header className="h-16 bg-navy-950 border-b border-navy-800 text-white flex items-center justify-between px-6 z-20 shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-blue-500 flex items-center justify-center shadow-md shadow-brand-900/40">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="font-bold text-lg tracking-tight text-white flex items-center gap-2">
              ClaimGuard <span className="text-xs px-2 py-0.5 rounded bg-brand-500/20 text-brand-300 border border-brand-500/30">AI Enterprise</span>
            </div>
            <p className="text-xs text-slate-400">Claims Officer & SIU Investigation Workbench</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-full bg-navy-900 border border-slate-700/60 text-xs">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="text-slate-300 font-mono">5 LangGraph Agents Active</span>
          </div>

          <div className="flex items-center gap-3 border-l border-navy-800 pl-4">
            <div className="text-right">
              <div className="text-sm font-semibold text-slate-200">{user?.full_name || 'Insurance Officer'}</div>
              <div className="text-xs text-brand-400 uppercase tracking-wider font-mono font-bold">
                {user?.role || 'Officer'}
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-navy-900 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Body with Sidebar and Main Workbench */}
      <div className="flex flex-1 overflow-hidden">
        {/* Navigation Sidebar */}
        <aside className="w-64 bg-navy-900 border-r border-navy-800 flex flex-col justify-between py-5 shrink-0 text-slate-300">
          <div className="space-y-6">
            <div className="px-4">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Portal Navigation</p>
              <nav className="space-y-1">
                {navItems.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                        isActive
                          ? 'bg-brand-600 text-white shadow-md shadow-brand-900/40 font-semibold'
                          : 'text-slate-300 hover:bg-navy-800 hover:text-white'
                      }`
                    }
                  >
                    <item.icon className="w-4 h-4" />
                    {item.label}
                  </NavLink>
                ))}
              </nav>
            </div>

            {/* Insurance Domains */}
            <div className="px-4">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Supported Lines</p>
              <div className="space-y-2">
                <div className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-navy-950/70 border border-navy-800 text-xs text-slate-300">
                  <Car className="w-4 h-4 text-brand-400 shrink-0" />
                  <div>
                    <div className="font-semibold text-white">Motor Insurance</div>
                    <div className="text-[11px] text-slate-400">RC, Estimates, Invoices, FIR</div>
                  </div>
                </div>
                <div className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-navy-950/70 border border-navy-800 text-xs text-slate-300">
                  <Home className="w-4 h-4 text-purple-400 shrink-0" />
                  <div>
                    <div className="font-semibold text-white">Property Insurance</div>
                    <div className="text-[11px] text-slate-400">Fire, Deeds, Incident Photos</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Active AI Multi-Agent Stack */}
            <div className="px-4">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <Cpu className="w-3.5 h-3.5 text-brand-400" /> AI Agent Pipeline
              </p>
              <div className="text-[11px] space-y-1.5 text-slate-300 font-mono bg-navy-950/60 p-3 rounded-lg border border-navy-800">
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 1. Doc Extraction
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 2. Policy Verification
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 3. Cross-Doc Consistency
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 4. Hybrid ML Anomaly
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 5. Investigation Report
                </div>
              </div>
            </div>
          </div>

          <div className="px-4 text-[11px] text-slate-500 font-mono border-t border-navy-800 pt-3">
            Environment: Production <br />
            Security: TLS 1.3 / JWT RBAC
          </div>
        </aside>

        {/* Workbench Content */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8 max-w-7xl mx-auto w-full custom-scrollbar">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
