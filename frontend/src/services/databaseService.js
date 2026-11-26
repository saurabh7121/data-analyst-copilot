import { request } from './api';

export const databaseService = {
  /**
   * Health check for FastAPI server.
   */
  async checkAppHealth() {
    return await request('/api/health');
  },

  /**
   * Live database connectivity probe.
   */
  async checkDatabaseHealth() {
    return await request('/api/health/db');
  },

  /**
   * Complete relational schema catalog.
   */
  async getFullSchema() {
    return await request('/api/schema');
  },

  /**
   * Approved tables list.
   */
  async listTables() {
    return await request('/api/schema/tables');
  },

  /**
   * Detailed definition for a specific table.
   */
  async getTableDetails(tableName) {
    return await request(`/api/schema/tables/${tableName}`);
  },

  async deleteTable(tableName) {
    return await request(`/api/schema/tables/${tableName}`, { method: 'DELETE' });
  },

  async connectDatabase(payload) {
    return await request('/api/database/connect', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async resetDatabase() {
    return await request('/api/database/reset', { method: 'POST' });
  },

  async uploadCSV(file, tableName = '') {
    const formData = new FormData();
    formData.append('file', file);
    if (tableName) formData.append('table_name', tableName);

    const token = localStorage.getItem('copilot_access_token');
    const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
    const res = await fetch(`${baseUrl}/api/database/upload-csv`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data?.detail?.message || data?.message || 'CSV upload failed.');
    }
    return data;
  }
};
