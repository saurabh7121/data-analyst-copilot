import React from 'react';
import { Lightbulb, Clock, Hash, CheckCircle2, AlertCircle } from 'lucide-react';

export default function AIExplanation({ question, explanation, rowCount, executionTimeMs, needsClarification, clarificationQuestion }) {
  if (needsClarification) {
    return (
      <div className="bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 rounded-xl p-5 text-amber-900 dark:text-amber-200">
        <div className="flex items-start space-x-3">
          <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
          <div>
            <h4 className="font-semibold text-sm">Clarification Needed</h4>
            <p className="text-sm mt-1 text-amber-800 dark:text-amber-300">
              {clarificationQuestion || explanation}
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-3">
          <div className="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/50 flex items-center justify-center text-primary-600 dark:text-primary-400 shrink-0">
            <Lightbulb className="w-4 h-4" />
          </div>
          <div>
            <span className="text-xs font-semibold text-primary-600 dark:text-primary-400 uppercase tracking-wider">AI Executive Finding</span>
            <p className="text-sm text-slate-800 dark:text-slate-200 font-medium mt-1 leading-relaxed">
              {explanation || "Analysis computed from PostgreSQL business tables."}
            </p>
          </div>
        </div>

        {/* Query Stats */}
        <div className="flex items-center space-x-3 shrink-0 ml-4">
          <div className="flex items-center space-x-1.5 text-xs text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/60 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700/60">
            <Clock className="w-3.5 h-3.5" />
            <span>{executionTimeMs} ms</span>
          </div>

          <div className="flex items-center space-x-1.5 text-xs text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/60 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700/60">
            <Hash className="w-3.5 h-3.5" />
            <span>{rowCount} rows</span>
          </div>
        </div>
      </div>
    </div>
  );
}
