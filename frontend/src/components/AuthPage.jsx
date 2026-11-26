import React, { useEffect, useRef, useState } from 'react';
import { authService } from '../services/authService';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState('login'); // 'login' | 'signup' | 'forgot' | 'reset'
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const googleBtnRef = useRef(null);

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || (mode !== 'login' && mode !== 'signup')) return;

    const initGoogle = () => {
      if (!window.google?.accounts?.id || !googleBtnRef.current) return;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: async (response) => {
          setError('');
          setLoading(true);
          try {
            const data = await authService.googleLogin(response.credential);
            onAuthSuccess(data.user);
          } catch (err) {
            setError(err.message || 'Google sign-in failed.');
          } finally {
            setLoading(false);
          }
        },
      });
      googleBtnRef.current.innerHTML = '';
      window.google.accounts.id.renderButton(googleBtnRef.current, {
        theme: 'outline',
        size: 'large',
        width: '100%',
      });
    };

    if (window.google?.accounts?.id) {
      initGoogle();
      return;
    }

    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.defer = true;
    script.onload = initGoogle;
    document.body.appendChild(script);
  }, [mode, onAuthSuccess]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setLoading(true);

    try {
      if (mode === 'login') {
        const data = await authService.login(email, password);
        onAuthSuccess(data.user);
      } else if (mode === 'signup') {
        const data = await authService.signup(fullName, email, password);
        onAuthSuccess(data.user);
      } else if (mode === 'forgot') {
        const res = await authService.forgotPassword(email);
        setInfo(res.message + (res.reset_token_dev ? ` (Dev token: ${res.reset_token_dev})` : ''));
        if (res.reset_token_dev) setResetToken(res.reset_token_dev);
        setMode('reset');
      } else if (mode === 'reset') {
        const res = await authService.resetPassword(resetToken, password);
        setInfo(res.message);
        setPassword('');
        setMode('login');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#d4d3d1] dark:bg-slate-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-[#fafaf9] dark:bg-slate-900 border border-[#c2c2c2] dark:border-slate-800 rounded-2xl shadow-sm p-8">
        <div className="mb-6 text-center">
          <div className="inline-flex w-11 h-11 bg-[#243d0f] rounded-xl items-center justify-center text-white font-bold text-lg mb-3">
            SQL
          </div>
          <h1 className="text-xl font-bold text-[#243d0f] dark:text-white">Data Analyst Copilot</h1>
          <p className="text-xs text-slate-500 mt-1">
            {mode === 'login' && 'Sign in to your analytics workspace'}
            {mode === 'signup' && 'Create an account to get started'}
            {mode === 'forgot' && 'Request a password reset token'}
            {mode === 'reset' && 'Set a new password'}
          </p>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
            {error}
          </div>
        )}
        {info && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs break-all">
            {info}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'signup' && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">Full Name</label>
              <input
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="Alex Morgan"
              />
            </div>
          )}

          {(mode === 'login' || mode === 'signup' || mode === 'forgot') && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="you@company.com"
              />
            </div>
          )}

          {mode === 'reset' && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">Reset Token</label>
              <input
                type="text"
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white font-mono"
                placeholder="Paste reset token"
              />
            </div>
          )}

          {(mode === 'login' || mode === 'signup' || mode === 'reset') && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                {mode === 'reset' ? 'New Password (min 8 chars)' : 'Password'}
              </label>
              <input
                type="password"
                required
                minLength={mode === 'login' ? 1 : 8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
                placeholder="••••••••"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-[#243d0f] hover:bg-[#1b2e0b] text-white text-sm font-semibold rounded-lg transition disabled:opacity-50"
          >
            {loading
              ? 'Please wait...'
              : mode === 'login'
                ? 'Sign In'
                : mode === 'signup'
                  ? 'Create Account'
                  : mode === 'forgot'
                    ? 'Send Reset Token'
                    : 'Reset Password'}
          </button>
        </form>

        {(mode === 'login' || mode === 'signup') && GOOGLE_CLIENT_ID && (
          <div className="mt-4">
            <div className="relative my-3 flex items-center">
              <div className="flex-grow border-t border-slate-200 dark:border-slate-700" />
              <span className="px-2 text-[11px] text-slate-400">OR</span>
              <div className="flex-grow border-t border-slate-200 dark:border-slate-700" />
            </div>
            <div ref={googleBtnRef} className="flex justify-center" />
          </div>
        )}

        <div className="mt-5 flex items-center justify-between text-xs text-slate-500">
          {mode === 'login' ? (
            <>
              <button type="button" onClick={() => { setError(''); setMode('signup'); }} className="text-indigo-600 hover:underline">
                Create account
              </button>
              <button type="button" onClick={() => { setError(''); setMode('forgot'); }} className="hover:underline">
                Forgot password?
              </button>
            </>
          ) : (
            <button type="button" onClick={() => { setError(''); setMode('login'); }} className="text-indigo-600 hover:underline">
              Back to Sign In
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
