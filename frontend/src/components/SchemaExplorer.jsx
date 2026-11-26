import React, { useState, useEffect } from 'react';
import { databaseService } from '../services/databaseService';
import { Table, Key, ArrowRight, Layers, RefreshCw, Trash2 } from 'lucide-react';

export default function SchemaExplorer() {
  const [schema, setSchema] = useState(null);
  const [selectedTable, setSelectedTable] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchSchema = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await databaseService.getFullSchema();
      setSchema(data);
      if (data?.tables?.length > 0) {
        setSelectedTable(data.tables[0]);
      }
    } catch (err) {
      setError(err.message || 'Failed to fetch schema catalog.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSchema();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <RefreshCw className="w-5 h-5 animate-spin mr-2" />
        <span>Introspecting PostgreSQL schema...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 rounded-xl p-6 text-rose-800 dark:text-rose-300">
        <p className="font-semibold text-sm">Schema Introspection Error</p>
        <p className="text-xs mt-1">{error}</p>
        <button onClick={fetchSchema} className="mt-3 text-xs bg-rose-600 text-white px-3 py-1.5 rounded-lg hover:bg-rose-700">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {/* Table Selector */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm">
        <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center space-x-2">
            <Layers className="w-4 h-4 text-primary-500" />
            <h3 className="font-semibold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
              Database Tables ({schema?.tables_count || 0})
            </h3>
          </div>
          <button onClick={fetchSchema} title="Refresh Schema" className="text-slate-400 hover:text-slate-600">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="space-y-1.5">
          {schema?.tables?.map((tbl) => {
            const isSelected = selectedTable?.table_name === tbl.table_name;
            return (
              <button
                key={tbl.table_name}
                onClick={() => setSelectedTable(tbl)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-mono font-medium transition-colors ${
                  isSelected
                    ? 'bg-primary-50 dark:bg-primary-950/50 text-primary-600 dark:text-primary-400 border border-primary-200 dark:border-primary-800'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/60'
                }`}
              >
                <span>{tbl.table_name}</span>
                <span className="text-[10px] text-slate-400 font-sans">{tbl.columns.length} cols</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Table Details */}
      <div className="md:col-span-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-sm">
        {selectedTable ? (
          <div>
            <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="text-base font-bold font-mono text-slate-900 dark:text-white flex items-center space-x-2">
                  <Table className="w-4 h-4 text-primary-500" />
                  <span>{selectedTable.table_name}</span>
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">PostgreSQL Table Definition</p>
              </div>
              <button
                onClick={async () => {
                  if (!window.confirm(`Delete table "${selectedTable.table_name}" from PostgreSQL?`)) return;
                  try {
                    await databaseService.deleteTable(selectedTable.table_name);
                    fetchSchema();
                  } catch (e) {
                    alert(e.message || 'Failed to delete table.');
                  }
                }}
                className="flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-rose-600 hover:bg-rose-50 border border-rose-200 transition-colors"
                title="Delete Table"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete</span>
              </button>

              {selectedTable.primary_keys?.length > 0 && (
                <div className="flex items-center space-x-1.5 text-xs text-amber-600 bg-amber-50 dark:bg-amber-950/40 px-2.5 py-1 rounded-md border border-amber-200 dark:border-amber-800/60">
                  <Key className="w-3.5 h-3.5" />
                  <span className="font-mono">PK: {selectedTable.primary_keys.join(', ')}</span>
                </div>
              )}
            </div>

            {/* Column List */}
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead className="bg-slate-50 dark:bg-slate-950/60 text-slate-500 uppercase font-semibold">
                  <tr>
                    <th className="py-2.5 px-3">Column Name</th>
                    <th className="py-2.5 px-3">Data Type</th>
                    <th className="py-2.5 px-3">Nullable</th>
                    <th className="py-2.5 px-3">Key</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300 font-mono">
                  {selectedTable.columns?.map((col, idx) => (
                    <tr key={idx} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                      <td className="py-2 px-3 font-semibold text-slate-900 dark:text-white">{col.column_name}</td>
                      <td className="py-2 px-3 text-indigo-600 dark:text-indigo-400">{col.data_type}</td>
                      <td className="py-2 px-3 text-slate-400">{col.is_nullable ? 'YES' : 'NO'}</td>
                      <td className="py-2 px-3">
                        {col.is_primary_key && (
                          <span className="bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-400 px-1.5 py-0.5 rounded text-[10px] font-bold">
                            PK
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Foreign Keys */}
            {selectedTable.foreign_keys?.length > 0 && (
              <div className="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">Relational Foreign Keys</h4>
                <div className="space-y-1.5">
                  {selectedTable.foreign_keys.map((fk, idx) => (
                    <div key={idx} className="flex items-center space-x-2 text-xs font-mono text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/40 p-2 rounded border border-slate-200 dark:border-slate-700/60">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">{fk.column}</span>
                      <ArrowRight className="w-3.5 h-3.5 text-slate-400" />
                      <span className="text-primary-600 dark:text-primary-400">{fk.foreign_table}.{fk.foreign_column}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs text-slate-400">Select a table to inspect schema.</p>
        )}
      </div>
    </div>
  );
}
