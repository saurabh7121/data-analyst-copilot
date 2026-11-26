import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import QueryInput from './components/QueryInput';
import AIExplanation from './components/AIExplanation';
import SQLPreview from './components/SQLPreview';
import ResultsTable from './components/ResultsTable';
import ChartView from './components/ChartView';
import SchemaExplorer from './components/SchemaExplorer';
import QueryHistory from './components/QueryHistory';
import AuthPage from './components/AuthPage';
import ConnectDatabase from './components/ConnectDatabase';
import { queryService } from './services/queryService';
import { databaseService } from './services/databaseService';
import { authService } from './services/authService';
import { Table, BarChart3, AlertCircle } from 'lucide-react';

export default function App() {
  const [user, setUser] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [viewMode, setViewMode] = useState('chart'); // 'chart' | 'table'

  // Current Query State
  const [queryResult, setQueryResult] = useState(null);

  // Database Connection Status
  const [dbStatus, setDbStatus] = useState({ connected: false, database: 'analytics_db' });
  const [availableTables, setAvailableTables] = useState([]);
  const [selectedTargetTable, setSelectedTargetTable] = useState('');

  // Query History State (LocalStorage backed)
  const [history, setHistory] = useState(() => {
    try {
      const saved = localStorage.getItem('copilot_query_history');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  // Check Database Connectivity on Mount
  const checkDb = async () => {
    try {
      const res = await databaseService.checkDatabaseHealth();
      setDbStatus({ connected: true, database: res.database });
      const tbls = await databaseService.listTables();
      if (Array.isArray(tbls)) setAvailableTables(tbls);
    } catch {
      setDbStatus({ connected: false, database: 'analytics_db' });
    }
  };

  useEffect(() => {
    const initAuth = async () => {
      if (authService.getToken()) {
        try {
          const me = await authService.getMe();
          setUser(me);
        } catch {
          authService.logout();
        }
      }
      setAuthChecked(true);
    };
    initAuth();
    checkDb();
  }, []);

  // Save history to localStorage
  useEffect(() => {
    try {
      localStorage.setItem('copilot_query_history', JSON.stringify(history));
    } catch (e) {
      console.error('Failed to save query history to localStorage:', e);
    }
  }, [history]);

  // Dark Mode DOM Class Toggle
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);

  // Handle Query Submission
  const handleSubmitQuery = async () => {
    if (!question.trim()) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await queryService.askQuestion(question.trim());

      setQueryResult(response);

      // Default to chart if chart_suggestion is provided and suitable, otherwise table
      if (response.chart_suggestion && response.rows?.length > 0) {
        setViewMode('chart');
      } else {
        setViewMode('table');
      }

      // Add to local history
      const historyItem = {
        question: question.trim(),
        sql: response.sql,
        rowCount: response.row_count,
        timestamp: Date.now()
      };
      setHistory(prev => [historyItem, ...prev.slice(0, 24)]); // Keep last 25 queries

    } catch (err) {
      setError(err.message || 'An error occurred while executing your query.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleGenerateOnly = async (queryText) => {
    const q = queryText || question;
    if (!q.trim()) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await queryService.generateSQL(q.trim());
      setQueryResult({
        success: data.success,
        question: q.trim(),
        sql: data.sql,
        explanation: data.explanation || 'SQL preview generated (not executed).',
        columns: [],
        rows: [],
        row_count: 0,
        execution_time_ms: 0,
        chart_suggestion: data.chart_suggestion,
        needs_clarification: data.needs_clarification,
        clarification_question: data.clarification_question,
      });
      setViewMode('table');
    } catch (err) {
      setError(err.message || 'Failed to generate SQL preview.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleExecuteSQL = async (rawSql) => {
    const sqlText = rawSql || question;
    if (!sqlText.trim()) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await queryService.executeSQL(sqlText.trim());
      setQueryResult({
        success: data.success,
        question: 'Direct SQL Execution',
        sql: sqlText.trim(),
        explanation: `Executed read-only SQL query (${data.row_count} rows returned in ${data.execution_time_ms} ms).`,
        columns: data.columns || [],
        rows: data.rows || [],
        row_count: data.row_count || 0,
        execution_time_ms: data.execution_time_ms || 0,
        chart_suggestion: null,
        needs_clarification: false,
      });
      setViewMode('table');
    } catch (err) {
      setError(err.message || 'SQL execution failed.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = () => {
    authService.logout();
    setUser(null);
    setQueryResult(null);
    setError(null);
  };

  const handleSelectHistoryItem = (item) => {
    setQuestion(item.question);
    setCurrentTab('dashboard');
  };

  const handleClearHistory = () => {
    setHistory([]);
    try {
      localStorage.removeItem('copilot_query_history');
    } catch (e) {}
  };

  if (!authChecked) {
    return null;
  }

  if (!user) {
    return <AuthPage onAuthSuccess={setUser} />;
  }

  return (
    <div className="flex h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 font-sans overflow-hidden">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        setCurrentTab={setCurrentTab}
        onNewQuery={() => {
          setQuestion('');
          setQueryResult(null);
          setError(null);
          setCurrentTab('dashboard');
        }}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header
          dbStatus={dbStatus}
          onRefreshDb={checkDb}
          isDarkMode={isDarkMode}
          setIsDarkMode={setIsDarkMode}
          user={user}
          onLogout={handleLogout}
        />

        <main className="flex-1 overflow-y-auto p-8 max-w-6xl w-full mx-auto space-y-6">
          {currentTab === 'dashboard' && (
            <>
              {/* Query Input Section */}
              <QueryInput
                question={question}
                setQuestion={setQuestion}
                onSubmit={(qOverride) => {
                  const raw = qOverride || question;
                  const finalQ = selectedTargetTable ? `[Focus on table: ${selectedTargetTable}] ${raw}` : raw;
                  handleSubmitQuery(finalQ);
                }}
                onGenerateOnly={handleGenerateOnly}
                onExecuteSQL={handleExecuteSQL}
                isLoading={isLoading}
                tables={availableTables}
                selectedTable={selectedTargetTable}
                setSelectedTable={setSelectedTargetTable}
                dbName={dbStatus.database}
              />

              {/* Error Alert */}
              {error && (
                <div className="bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 rounded-xl p-4 text-rose-800 dark:text-rose-200 flex items-start space-x-3">
                  <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-sm font-semibold">Query Processing Error</h4>
                    <p className="text-xs mt-1 text-rose-700 dark:text-rose-300 leading-relaxed">{error}</p>
                  </div>
                </div>
              )}

              {/* Active Results Deck */}
              {queryResult && (
                <div className="space-y-4">
                  {/* AI Explanation & Metric Stats */}
                  <AIExplanation
                    question={queryResult.question}
                    explanation={queryResult.explanation}
                    rowCount={queryResult.row_count}
                    executionTimeMs={queryResult.execution_time_ms}
                    needsClarification={queryResult.needs_clarification}
                    clarificationQuestion={queryResult.clarification_question}
                  />

                  {/* SQL Preview Box */}
                  <SQLPreview sql={queryResult.sql} />

                  {/* View Mode Switcher (Chart vs Table) */}
                  {!queryResult.needs_clarification && queryResult.rows?.length > 0 && (
                    <div className="flex items-center justify-between pt-2">
                      <div className="flex items-center space-x-1 bg-slate-200 dark:bg-slate-800 p-1 rounded-lg">
                        <button
                          onClick={() => setViewMode('chart')}
                          className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                            viewMode === 'chart'
                              ? 'bg-white dark:bg-slate-900 text-primary-600 dark:text-primary-400 shadow-sm'
                              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900'
                          }`}
                        >
                          <BarChart3 className="w-3.5 h-3.5" />
                          <span>Visual Chart</span>
                        </button>

                        <button
                          onClick={() => setViewMode('table')}
                          className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                            viewMode === 'table'
                              ? 'bg-white dark:bg-slate-900 text-primary-600 dark:text-primary-400 shadow-sm'
                              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900'
                          }`}
                        >
                          <Table className="w-3.5 h-3.5" />
                          <span>Data Table</span>
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Chart or Table Rendering */}
                  {!queryResult.needs_clarification && queryResult.rows?.length > 0 && (
                    <div>
                      {viewMode === 'chart' ? (
                        <ChartView
                          columns={queryResult.columns}
                          rows={queryResult.rows}
                          chartSuggestion={queryResult.chart_suggestion}
                        />
                      ) : (
                        <ResultsTable
                          columns={queryResult.columns}
                          rows={queryResult.rows}
                        />
                      )}
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          {currentTab === 'schema' && (
            <div>
              <div className="mb-6">
                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Relational Schema Catalog</h3>
                <p className="text-xs text-slate-500">Live introspection from PostgreSQL information_schema</p>
              </div>
              <SchemaExplorer />
            </div>
          )}

          {currentTab === 'history' && (
            <div>
              <div className="mb-6">
                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Query Session History</h3>
                <p className="text-xs text-slate-500">Review and rerun your recent natural-language inquiries</p>
              </div>
              <QueryHistory
                history={history}
                onSelectQuery={handleSelectHistoryItem}
                onClearHistory={handleClearHistory}
              />
            </div>
          )}

          {currentTab === 'settings' && (
            <div className="space-y-6">
              <ConnectDatabase onConnected={checkDb} />
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-8 max-w-xl">
              <h3 className="text-base font-bold text-slate-900 dark:text-white mb-2">System Configuration</h3>
              <p className="text-xs text-slate-500 mb-6">Environment parameters configured in backend/.env</p>
              <div className="space-y-4 text-xs font-mono">
                <div className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                  <span className="text-slate-500 font-sans">Active AI Provider:</span>
                  <span className="font-semibold text-primary-600">Google Gemini (1.5 Flash)</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                  <span className="text-slate-500 font-sans">SQL AST Engine:</span>
                  <span className="font-semibold text-emerald-600">SQLGlot 30.33.0</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                  <span className="text-slate-500 font-sans">Database Role:</span>
                  <span className="font-semibold text-slate-700 dark:text-slate-300">analyst_readonly</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                  <span className="text-slate-500 font-sans">Query Statement Timeout:</span>
                  <span className="font-semibold text-slate-700 dark:text-slate-300">5000 ms</span>
                </div>
                <div className="flex justify-between py-2 border-b border-slate-100 dark:border-slate-800">
                  <span className="text-slate-500 font-sans">Max Result Rows:</span>
                  <span className="font-semibold text-slate-700 dark:text-slate-300">100 rows</span>
                </div>
              </div>
            </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
