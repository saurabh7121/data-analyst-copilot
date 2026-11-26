import React, { useMemo } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid
} from 'recharts';
import { BarChart3, AlertCircle } from 'lucide-react';

const PALETTE = ['#6366f1', '#3b82f6', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'];

export default function ChartView({ columns, rows, chartSuggestion }) {
  if (!rows || rows.length === 0 || !columns || columns.length < 2) {
    return (
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-8 text-center text-slate-500">
        <AlertCircle className="w-8 h-8 mx-auto mb-2 opacity-60 text-amber-500" />
        <p className="text-sm font-medium">Dataset has insufficient columns or rows to generate a visual chart.</p>
      </div>
    );
  }

  // Determine X-axis and Y-axis keys safely
  const { xAxisKey, yAxisKey, chartType } = useMemo(() => {
    let type = chartSuggestion?.type?.toLowerCase() || 'bar';
    let x = chartSuggestion?.x_axis;
    let y = chartSuggestion?.y_axis;

    // Validate that suggested keys exist in columns
    if (!x || !columns.includes(x)) {
      x = columns[0];
    }
    if (!y || !columns.includes(y)) {
      // Find first numeric column
      y = columns.find(c => c !== x && rows.some(r => typeof r[c] === 'number')) || columns[1];
    }

    return { xAxisKey: x, yAxisKey: y, chartType: type };
  }, [columns, rows, chartSuggestion]);

  // Format data for chart
  const formattedData = useMemo(() => {
    return rows.slice(0, 50).map(r => ({
      ...r,
      [yAxisKey]: typeof r[yAxisKey] === 'number' ? r[yAxisKey] : parseFloat(r[yAxisKey]) || 0
    }));
  }, [rows, yAxisKey]);

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100 dark:border-slate-800">
        <div className="flex items-center space-x-2">
          <BarChart3 className="w-4 h-4 text-primary-500" />
          <h3 className="font-semibold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
            Interactive Visualization ({chartType.toUpperCase()})
          </h3>
        </div>
        <span className="text-xs text-slate-500 font-mono">
          X: <span className="text-primary-600 dark:text-primary-400 font-semibold">{xAxisKey}</span> | Y: <span className="text-primary-600 dark:text-primary-400 font-semibold">{yAxisKey}</span>
        </span>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          {chartType === 'line' ? (
            <LineChart data={formattedData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey={xAxisKey} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
              />
              <Legend />
              <Line type="monotone" dataKey={yAxisKey} stroke="#6366f1" strokeWidth={2.5} dot={{ r: 4 }} activeDot={{ r: 6 }} />
            </LineChart>
          ) : chartType === 'pie' ? (
            <PieChart>
              <Pie
                data={formattedData.slice(0, 8)}
                dataKey={yAxisKey}
                nameKey={xAxisKey}
                cx="50%"
                cy="50%"
                outerRadius={90}
                label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
              >
                {formattedData.map((_, index) => (
                  <Cell key={`cell-${index}`} fill={PALETTE[index % PALETTE.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
              />
              <Legend />
            </PieChart>
          ) : (
            <BarChart data={formattedData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey={xAxisKey} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff', fontSize: '12px' }}
              />
              <Legend />
              <Bar dataKey={yAxisKey} fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
