/**
 * Centralized HTTP Client using native browser Fetch API.
 * Follows the Ponytail Lazy Senior Developer guideline (zero bloat, no Axios dependency).
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const token = localStorage.getItem('copilot_access_token');
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {})
  };

  try {
    const response = await fetch(url, { ...options, headers });
    const data = await response.json();

    if (!response.ok) {
      if (response.status === 401) {
        localStorage.removeItem('copilot_access_token');
      }
      const errorMsg = data?.message || data?.error?.message || data?.detail?.message || `HTTP ${response.status} Error`;
      const err = new Error(errorMsg);
      err.status = response.status;
      err.data = data;
      throw err;
    }

    return data;
  } catch (error) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      const connErr = new Error('Cannot connect to the FastAPI backend. Please ensure the server is running on port 8000.');
      connErr.status = 503;
      throw connErr;
    }
    throw error;
  }
}
