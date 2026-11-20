import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FilePlus, 
  FileText, 
  Bot, 
  ShieldAlert, 
  UserCheck, 
  History,
  Car,
  Home
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/submit', label: 'Submit New Claim', icon: FilePlus },
    { to: '/claims', label: 'All Claims', icon: FileText },
  ];

  return (
    <aside className="w-64 bg-navy-950 border-r border-navy-800 flex flex-col justify-between py-5 shrink-0 text-slate-300">
      <div className="space-y-6">
        <div className="px-5">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Navigation</p>
          <nav className="space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-brand-600 text-white shadow-sm'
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

        <div className="px-5">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Supported Domains</p>
          <div className="space-y-2">
            <div className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-navy-900/70 border border-navy-800 text-xs text-slate-300">
              <Car className="w-4 h-4 text-brand-400 shrink-0" />
              <div>
                <div className="font-semibold text-white">Motor Insurance</div>
                <div className="text-[11px] text-slate-400">RC, FIR, Estimates, Invoices</div>
              </div>
            </div>
            <div className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-navy-900/70 border border-navy-800 text-xs text-slate-300">
              <Home className="w-4 h-4 text-indigo-400 shrink-0" />
              <div>
                <div className="font-semibold text-white">Property Insurance</div>
                <div className="text-[11px] text-slate-400">Fire, Deeds, Incident Reports</div>
              </div>
            </div>
          </div>
        </div>

        <div className="px-5">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">LangGraph 5-Agent Pipeline</p>
          <div className="text-[11px] space-y-1.5 text-slate-400 font-mono bg-navy-900/50 p-3 rounded-lg border border-navy-800">
            <div className="flex items-center gap-1.5 text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-brand-400"></span> 1. Document Extractor
            </div>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> 2. Policy Validator (RAG)
            </div>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400"></span> 3. Evidence Verifier
            </div>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-400"></span> 4. Risk Assessor
            </div>
            <div className="flex items-center gap-1.5 text-slate-300">
              <span className="w-1.5 h-1.5 rounded-full bg-purple-400"></span> 5. Report Generator
            </div>
          </div>
        </div>
      </div>

      <div className="px-5 text-xs text-slate-500">
        <p className="font-medium text-slate-400">ValueMomentum InsurTech</p>
        <p className="text-[10px]">Human-in-the-Loop Governance</p>
      </div>
    </aside>
  );
};
