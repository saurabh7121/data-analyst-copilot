import { request } from './api';

export const queryService = {
  /**
   * Submit a natural-language question for end-to-end processing.
   * Endpoint: POST /api/query/ask
   */
  async askQuestion(question, history = []) {
    return await request('/api/query/ask', {
      method: 'POST',
      body: JSON.stringify({ question, history })
    });
  },

  /**
   * Generate and validate SQL query only (preview mode).
   * Endpoint: POST /api/query/generate
   */
  async generateSQL(question) {
    return await request('/api/query/generate', {
      method: 'POST',
      body: JSON.stringify({ question })
    });
  },

  /**
   * Directly execute a verified analytical SQL query.
   * Endpoint: POST /api/query/execute
   */
  async executeSQL(sql) {
    return await request('/api/query/execute', {
      method: 'POST',
      body: JSON.stringify({ sql })
    });
  }
};
