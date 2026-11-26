import React from 'react';
import { Sparkles, Send, CornerDownLeft } from 'lucide-react';

export default function QueryInput({
  question,
  setQuestion,
  onSubmit,
  onGenerateOnly,
  onExecuteSQL,
  isLoading,
  tables = [],
  selectedTable = '',
  setSelectedTable,
  dbName = 'analytics_db',
}) {
  const [inputMode, setInputMode] = React.useState('ask'); // 'ask' | 'generate' | 'sql'

  const suggestedQueries = selectedTable
    ? [
        `Show the first 10 rows from ${selectedTable}`,
        `Count total records in ${selectedTable}`,
        `Show distinct categories or groups in ${selectedTable}`,
        `Show top 10 values in ${selectedTable}`,
        `Summarize key metrics from ${selectedTable}`,
      ]
    : [
        "Show the top 5 products by revenue",
        "Which city has the highest number of customers?",
        "Calculate monthly revenue",
        "Show orders grouped by status",
        "Find the top 10 customers by spending",
      ];

  const triggerAction = () => {
    if (isLoading || !question.trim()) return;
    if (inputMode === 'generate' && onGenerateOnly) {
      onGenerateOnly(question);
    } else if (inputMode === 'sql' && onExecuteSQL) {
      onExecuteSQL(question);
    } else {
      onSubmit();
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      triggerAction();
    }
  };

  return (
    <div className="bg-[#fafaf9] dark:bg-slate-900 rounded-2xl shadow-sm border border-[#c2c2c2] dark:border-slate-800 p-6">
      {/* Beginner-Friendly Mode Selector */}
      <div className="flex flex-wrap items-center gap-2 mb-3">
        {[
          { id: 'ask', label: 'Ask AI (Auto-Run)' },
          { id: 'generate', label: 'Preview SQL Only' },
          { id: 'sql', label: 'Run Raw SQL' },
        ].map((m) => (
          <button
            key={m.id}
            type="button"
            onClick={() => setInputMode(m.id)}
            className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
              inputMode === m.id
                ? 'bg-[#243d0f] text-white'
                : 'bg-[#d4d3d1]/60 text-[#243d0f] hover:bg-[#b1af9e]/40 dark:bg-slate-800 dark:text-slate-300'
            }`}
          >
            {m.label}
          </button>
        ))}

        {/* Database / Table Selector Pill (like an LLM model selector) */}
        {setSelectedTable && (
          <select
            value={selectedTable}
            onChange={(e) => setSelectedTable(e.target.value)}
            title="Select target database or uploaded table"
            className="ml-auto px-3 py-1 rounded-lg text-xs font-medium bg-white dark:bg-slate-800 text-[#243d0f] dark:text-slate-200 border border-[#c2c2c2] dark:border-slate-700 focus:outline-none focus:border-[#243d0f]"
          >
            <option value="">All Tables ({dbName} · :5432)</option>
            {tables.map((t) => (
              <option key={t} value={t}>
                {t} ({dbName} · :5432)
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="relative">
        <textarea
          rows={3}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isLoading}
          placeholder={
            inputMode === 'sql'
              ? "Enter a read-only SELECT query... (e.g. SELECT product_name, price FROM products LIMIT 5;)"
              : "Ask anything about your business data... (e.g. 'Show top 5 products by total revenue')"
          }
          className={`w-full bg-white dark:bg-slate-950 text-[#243d0f] dark:text-slate-100 placeholder-[#b1af9e] border border-[#c2c2c2] dark:border-slate-800 rounded-xl px-4 py-3.5 pr-14 text-sm focus:outline-none focus:ring-2 focus:ring-[#243d0f]/20 focus:border-[#243d0f] transition-all resize-none font-medium ${
            inputMode === 'sql' ? 'font-mono' : ''
          }`}
        />

        <button
          onClick={triggerAction}
          disabled={isLoading || !question.trim()}
          className="absolute right-3.5 bottom-4 p-2.5 rounded-lg bg-[#243d0f] text-white hover:bg-[#1b2e0b] disabled:opacity-40 disabled:cursor-not-allowed transition-all shadow-sm"
          title="Submit (Enter)"
        >
          {isLoading ? (
            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <Send className="w-4 h-4" />
          )}
        </button>
      </div>

      <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
        <div className="flex items-center space-x-2">
          <Sparkles className="w-3.5 h-3.5 text-primary-500" />
          <span>Click a sample question to try:</span>
        </div>
        <div className="flex items-center space-x-1">
          <kbd className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 font-mono text-[10px]">Enter</kbd>
          <span>to submit</span>
        </div>
      </div>

      {/* Suggested Questions Chips */}
      <div className="mt-2.5 flex flex-wrap gap-2">
        {suggestedQueries.map((sq, idx) => (
          <button
            key={idx}
            onClick={() => setQuestion(sq)}
            className="text-xs bg-slate-100 hover:bg-primary-50 dark:bg-slate-800/70 dark:hover:bg-primary-950/40 text-slate-700 hover:text-primary-600 dark:text-slate-300 dark:hover:text-primary-300 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700/60 transition-colors"
          >
            {sq}
          </button>
        ))}
      </div>
    </div>
  );
}
