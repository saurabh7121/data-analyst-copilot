import React from 'react';
import { Database, PlusCircle, LayoutDashboard, History, Table, Settings } from 'lucide-react';

export default function Sidebar({ currentTab, setCurrentTab, onNewQuery }) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'schema', label: 'Schema Explorer', icon: Table },
    { id: 'history', label: 'Query History', icon: History },
    { id: 'settings', label: 'Data Sources & CSV', icon: Settings },
  ];

  return (
    <aside className="w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col h-screen shrink-0">
      {/* Brand Header */}
      <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center space-x-3">
        <div className="w-9 h-9 rounded-xl bg-primary-600 flex items-center justify-center text-white shadow-md shadow-primary-500/20">
          <Database className="w-5 h-5" />
        </div>
        <div>
          <h1 className="font-bold text-slate-900 dark:text-white text-base leading-tight">Data Analyst</h1>
          <p className="text-xs text-primary-600 dark:text-primary-400 font-semibold uppercase tracking-wider">Copilot AI</p>
        </div>
      </div>

      {/* New Query Action */}
      <div className="p-4">
        <button
          onClick={onNewQuery}
          className="w-full flex items-center justify-center space-x-2 py-2.5 px-4 bg-primary-600 hover:bg-primary-700 text-white rounded-lg font-medium text-sm transition-colors shadow-sm"
        >
          <PlusCircle className="w-4 h-4" />
          <span>New Query</span>
        </button>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-3 py-2 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setCurrentTab(item.id)}
              className={`w-full flex items-center space-x-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-50 dark:bg-primary-950/50 text-primary-600 dark:text-primary-400 font-semibold'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? 'text-primary-600 dark:text-primary-400' : 'text-slate-400'}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-200 dark:border-slate-800">
        <div className="bg-slate-50 dark:bg-slate-800/50 p-3 rounded-lg border border-slate-200 dark:border-slate-700/60">
          <p className="text-xs font-medium text-slate-700 dark:text-slate-300">Model: Gemini 1.5 Flash</p>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">PostgreSQL Sandboxed</p>
        </div>
      </div>
    </aside>
  );
}
