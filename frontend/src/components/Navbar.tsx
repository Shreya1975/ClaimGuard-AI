import React from 'react';
import { Shield, Bell, User, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();

  return (
    <header className="h-16 bg-navy-900 border-b border-navy-800 text-white flex items-center justify-between px-6 z-20">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-gradient-to-tr from-brand-600 to-blue-500 flex items-center justify-center shadow-md shadow-brand-900/40">
          <Shield className="w-6 h-6 text-white" />
        </div>
        <div>
          <div className="font-bold text-lg tracking-tight text-white flex items-center gap-2">
            ClaimGuard <span className="text-xs px-2 py-0.5 rounded bg-brand-500/20 text-brand-200 border border-brand-500/30">AI</span>
          </div>
          <p className="text-xs text-slate-400">Explainable Multi-Agent Insurance Investigation</p>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-navy-800/80 border border-slate-700/60 text-xs">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span className="text-slate-300 font-medium">Multi-Agent Engine Online</span>
        </div>

        {user && (
          <div className="flex items-center gap-3 border-l border-navy-800 pl-4">
            <div className="text-right">
              <div className="text-sm font-medium text-slate-200">{user.full_name}</div>
              <div className="text-xs text-brand-300 uppercase tracking-wider font-semibold">{user.role}</div>
            </div>
            <button
              onClick={logout}
              title="Logout"
              className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-navy-800 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </header>
  );
};
