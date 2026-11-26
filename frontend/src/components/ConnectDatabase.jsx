import React, { useState } from 'react';
import { databaseService } from '../services/databaseService';

export default function ConnectDatabase({ onConnected }) {
  const [host, setHost] = useState('localhost');
  const [port, setPort] = useState('5432');
  const [database, setDatabase] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [csvFile, setCsvFile] = useState(null);
  const [csvTableName, setCsvTableName] = useState('');

  const handleConnect = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const res = await databaseService.connectDatabase({
        host: host.trim(),
        port: Number(port) || 5432,
        database: database.trim(),
        username: username.trim(),
        password,
      });
      setSuccess(`Connected to "${res.database}" (${res.tables_found} tables discovered).`);
      if (onConnected) onConnected();
    } catch (err) {
      setError(err.message || 'Failed to connect to database.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const res = await databaseService.resetDatabase();
      setSuccess(`Switched back to default "${res.database}" (${res.tables_found} tables).`);
      if (onConnected) onConnected();
    } catch (err) {
      setError(err.message || 'Failed to reset database.');
    } finally {
      setLoading(false);
    }
  };

  const handleCsvUpload = async (e) => {
    e.preventDefault();
    if (!csvFile) return;
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const res = await databaseService.uploadCSV(csvFile, csvTableName.trim());
      setSuccess(`Uploaded "${res.table_name}" (${res.rows_inserted} rows, ${res.columns.length} columns). You can now query it!`);
      setCsvFile(null);
      setCsvTableName('');
      if (onConnected) onConnected();
    } catch (err) {
      setError(err.message || 'CSV upload failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-xl">
      {/* Upload CSV Dataset Card */}
      <div className="bg-[#fafaf9] dark:bg-slate-900 border border-[#c2c2c2] dark:border-slate-800 rounded-2xl p-6">
        <h3 className="text-base font-bold text-[#243d0f] dark:text-white">Upload Company CSV Dataset</h3>
        <p className="text-xs text-[#6e6c5e] dark:text-slate-400 mt-1 mb-4">
          Upload any exported `.csv` file (up to 10,000 rows). It will be imported as a PostgreSQL table so you can query it with natural language.
        </p>

        {error && <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">{error}</div>}
        {success && <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs">{success}</div>}

        <form onSubmit={handleCsvUpload} className="space-y-3">
          <div>
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">CSV File</label>
            <input
              type="file"
              accept=".csv"
              required
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              className="w-full text-xs text-[#243d0f] dark:text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-[#243d0f] file:text-white hover:file:bg-[#1b2e0b]"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Table Name (optional)</label>
            <input
              type="text"
              placeholder="e.g. company_sales (defaults to filename)"
              value={csvTableName}
              onChange={(e) => setCsvTableName(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
            />
          </div>
          <button
            type="submit"
            disabled={loading || !csvFile}
            className="px-4 py-2 bg-[#243d0f] hover:bg-[#1b2e0b] text-white text-xs font-semibold rounded-lg transition disabled:opacity-50"
          >
            {loading ? 'Uploading...' : 'Upload & Import CSV'}
          </button>
        </form>
      </div>

      {/* Connect External PostgreSQL Card */}
      <div className="bg-[#fafaf9] dark:bg-slate-900 border border-[#c2c2c2] dark:border-slate-800 rounded-2xl p-6">
      <h3 className="text-base font-bold text-[#243d0f] dark:text-white">Connect Company PostgreSQL Database</h3>
      <p className="text-xs text-[#6e6c5e] dark:text-slate-400 mt-1 mb-4">
        Enter your PostgreSQL credentials (recommended: use a read-only user). Queries are still protected by SQLGlot AST guardrails and a 5-second timeout.
      </p>

      {error && <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">{error}</div>}
      {success && <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs">{success}</div>}

      <form onSubmit={handleConnect} className="space-y-3">
        <div className="grid grid-cols-3 gap-3">
          <div className="col-span-2">
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Host</label>
            <input
              type="text"
              required
              value={host}
              onChange={(e) => setHost(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Port</label>
            <input
              type="number"
              required
              value={port}
              onChange={(e) => setPort(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Database Name</label>
          <input
            type="text"
            required
            placeholder="company_analytics"
            value={database}
            onChange={(e) => setDatabase(e.target.value)}
            className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Username</label>
            <input
              type="text"
              required
              placeholder="readonly_user"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#243d0f] dark:text-slate-300 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-[#c2c2c2] dark:border-slate-700 bg-white dark:bg-slate-800"
            />
          </div>
        </div>

        <div className="flex items-center gap-3 pt-2">
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 bg-[#243d0f] hover:bg-[#1b2e0b] text-white text-xs font-semibold rounded-lg transition disabled:opacity-50"
          >
            {loading ? 'Connecting...' : 'Connect Database'}
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={handleReset}
            className="px-4 py-2 bg-[#d4d3d1] hover:bg-[#b1af9e] text-[#243d0f] text-xs font-semibold rounded-lg transition disabled:opacity-50"
          >
            Reset to Demo DB
          </button>
        </div>
      </form>
      </div>
    </div>
  );
}
