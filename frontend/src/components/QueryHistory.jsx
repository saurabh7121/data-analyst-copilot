import React from 'react';
import { History, Trash2, ArrowUpRight, Clock } from 'lucide-react';

export default function QueryHistory({ history, onSelectQuery, onClearHistory }) {
  if (!history || history.length === 0) {
    return (
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-8 text-center text-slate-500">
        <History className="w-8 h-8 mx-auto mb-2 opacity-50" />
        <p className="text-sm font-medium">No previous queries recorded in this session.</p>
        <p className="text-xs text-slate-400 mt-1">Queries you execute will be saved locally for quick recall.</p>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
      <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100 dark:border-slate-800">
        <div className="flex items-center space-x-2">
          <History className="w-4 h-4 text-primary-500" />
          <h3 className="font-semibold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
            Local Query History ({history.length})
          </h3>
        </div>

        <button
          onClick={onClearHistory}
          className="flex items-center space-x-1 text-xs text-rose-500 hover:text-rose-700 transition-colors"
        >
          <Trash2 className="w-3.5 h-3.5" />
          <span>Clear All</span>
        </button>
      </div>

      <div className="divide-y divide-slate-100 dark:divide-slate-800">
        {history.map((item, idx) => (
          <div key={idx} className="py-3 flex items-start justify-between hover:bg-slate-50/50 dark:hover:bg-slate-800/30 px-2 rounded-lg transition-colors">
            <div className="space-y-1 pr-4">
              <p className="text-sm font-medium text-slate-800 dark:text-slate-200 leading-snug">{item.question}</p>
              {item.sql && (
                <p className="text-xs font-mono text-slate-400 truncate max-w-xl">{item.sql}</p>
              )}
              <div className="flex items-center space-x-3 text-[11px] text-slate-400">
                <span className="flex items-center space-x-1">
                  <Clock className="w-3 h-3" />
                  <span>{new Date(item.timestamp).toLocaleTimeString()}</span>
                </span>
                <span>•</span>
                <span>{item.rowCount !== undefined ? `${item.rowCount} rows` : 'Executed'}</span>
              </div>
            </div>

            <button
              onClick={() => onSelectQuery(item)}
              className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-950/50 transition-colors shrink-0"
              title="Rerun this query"
            >
              <ArrowUpRight className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
