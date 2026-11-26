import React from 'react';
import { Table as TableIcon, Download } from 'lucide-react';

export default function ResultsTable({ columns, rows }) {
  if (!rows || rows.length === 0) {
    return (
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-8 text-center">
        <TableIcon className="w-8 h-8 text-slate-400 mx-auto mb-2 opacity-60" />
        <p className="text-sm font-medium text-slate-600 dark:text-slate-400">No records returned for this query.</p>
      </div>
    );
  }

  const exportCSV = () => {
    if (!columns || !rows.length) return;
    const header = columns.join(',');
    const rowsText = rows.map(r => columns.map(c => `"${r[c] !== undefined ? r[c] : ''}"`).join(',')).join('\n');
    const csvContent = "data:text/csv;charset=utf-8," + header + '\n' + rowsText;
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `query_results_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
      <div className="px-5 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <TableIcon className="w-4 h-4 text-slate-500" />
          <h3 className="font-semibold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">Tabular Dataset</h3>
          <span className="text-xs text-slate-400">({rows.length} rows)</span>
        </div>

        <button
          onClick={exportCSV}
          className="flex items-center space-x-1.5 text-xs text-slate-600 dark:text-slate-300 hover:text-primary-600 px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          <span>Export CSV</span>
        </button>
      </div>

      <div className="overflow-x-auto max-h-96">
        <table className="w-full text-left text-xs border-collapse">
          <thead className="bg-slate-50 dark:bg-slate-950/60 text-slate-600 dark:text-slate-400 uppercase font-semibold sticky top-0 border-b border-slate-200 dark:border-slate-800">
            <tr>
              {columns.map((col, idx) => (
                <th key={idx} className="py-3 px-4 whitespace-nowrap">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 text-slate-700 dark:text-slate-200 font-mono">
            {rows.map((row, rIdx) => (
              <tr key={rIdx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                {columns.map((col, cIdx) => (
                  <td key={cIdx} className="py-2.5 px-4 whitespace-nowrap">
                    {row[col] !== null && row[col] !== undefined ? String(row[col]) : <span className="text-slate-400 italic">null</span>}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
