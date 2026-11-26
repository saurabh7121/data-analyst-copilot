import React, { useState } from 'react';
import { Code2, Copy, Check, ChevronDown, ChevronUp, ShieldCheck } from 'lucide-react';

export default function SQLPreview({ sql }) {
  const [isCopied, setIsCopied] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(false);

  const handleCopy = () => {
    if (!sql) return;
    navigator.clipboard.writeText(sql);
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 2000);
  };

  if (!sql) return null;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-sm">
      {/* Code Header Bar */}
      <div className="px-4 py-2.5 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between text-xs">
        <div className="flex items-center space-x-2 text-slate-300 font-mono">
          <Code2 className="w-3.5 h-3.5 text-primary-400" />
          <span className="font-semibold text-slate-200">Generated PostgreSQL Query</span>
          <span className="flex items-center space-x-1 text-[11px] text-emerald-400 bg-emerald-950/40 px-2 py-0.5 rounded border border-emerald-800/50">
            <ShieldCheck className="w-3 h-3" />
            <span>AST Validated</span>
          </span>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handleCopy}
            className="flex items-center space-x-1 text-slate-400 hover:text-white px-2 py-1 rounded bg-slate-800/60 hover:bg-slate-800 transition-colors"
          >
            {isCopied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{isCopied ? 'Copied' : 'Copy SQL'}</span>
          </button>

          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="text-slate-400 hover:text-white p-1 rounded hover:bg-slate-800 transition-colors"
          >
            {isCollapsed ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronUp className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* SQL Body */}
      {!isCollapsed && (
        <div className="p-4 font-mono text-xs text-indigo-200 bg-slate-900/95 overflow-x-auto leading-relaxed">
          <code>{sql}</code>
        </div>
      )}
    </div>
  );
}
