import { request } from './api';

const TOKEN_KEY = 'copilot_access_token';

export const authService = {
  getToken() {
    return localStorage.getItem(TOKEN_KEY);
  },

  setToken(token) {
    localStorage.setItem(TOKEN_KEY, token);
  },

  logout() {
    localStorage.removeItem(TOKEN_KEY);
  },

  async signup(fullName, email, password) {
    const data = await request('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
    if (data.access_token) this.setToken(data.access_token);
    return data;
  },

  async login(email, password) {
    const data = await request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (data.access_token) this.setToken(data.access_token);
    return data;
  },

  async googleLogin(idToken) {
    const data = await request('/api/auth/google', {
      method: 'POST',
      body: JSON.stringify({ id_token: idToken }),
    });
    if (data.access_token) this.setToken(data.access_token);
    return data;
  },

  async forgotPassword(email) {
    return await request('/api/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  },

  async resetPassword(token, newPassword) {
    return await request('/api/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, new_password: newPassword }),
    });
  },

  async getMe() {
    return await request('/api/auth/me', { method: 'GET' });
  },
};
