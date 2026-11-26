import React from 'react';
import { Sun, Moon, RefreshCw, LogOut } from 'lucide-react';

export default function Header({ dbStatus, onRefreshDb, isDarkMode, setIsDarkMode, user, onLogout }) {
  return (
    <header className="h-16 bg-[#fafaf9] dark:bg-slate-900 border-b border-[#c2c2c2] dark:border-slate-800 px-8 flex items-center justify-between">
      <div>
        <h2 className="text-lg font-bold text-[#243d0f] dark:text-white">Analytics Workspace</h2>
        <p className="text-xs text-[#6e6c5e] dark:text-slate-400">Ask plain-English questions or run safe read-only SQL</p>
      </div>

      <div className="flex items-center space-x-3">
        {/* PostgreSQL Connection Badge */}
        <div className="flex items-center space-x-2 px-3 py-1.5 rounded-full bg-[#d4d3d1]/50 dark:bg-slate-800 text-xs border border-[#c2c2c2] dark:border-slate-700">
          <span className={`w-2 h-2 rounded-full ${dbStatus.connected ? 'bg-[#243d0f] animate-pulse' : 'bg-rose-500'}`} />
          <span className="font-medium text-[#243d0f] dark:text-slate-300">
            {dbStatus.connected ? `DB: ${dbStatus.database || 'Connected'}` : 'DB: Offline'}
          </span>
          <button
            onClick={onRefreshDb}
            title="Refresh Database Connection"
            className="text-[#6e6c5e] hover:text-[#243d0f] dark:hover:text-slate-200 ml-1"
          >
            <RefreshCw className="w-3 h-3" />
          </button>
        </div>

        {/* User & Sign Out */}
        {user && (
          <div className="flex items-center space-x-2 pl-2 border-l border-[#c2c2c2] dark:border-slate-700">
            <span className="text-xs font-medium text-[#243d0f] dark:text-slate-300 hidden sm:inline">
              {user.full_name}
            </span>
            <button
              onClick={onLogout}
              title="Sign Out"
              className="flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-[#243d0f] dark:text-slate-300 hover:bg-[#d4d3d1]/60 dark:hover:bg-slate-800 transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        )}

        {/* Theme Toggle */}
        <button
          onClick={() => setIsDarkMode(!isDarkMode)}
          className="p-2 rounded-lg text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          title="Toggle Light/Dark Theme"
        >
          {isDarkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
        </button>
      </div>
    </header>
  );
}
