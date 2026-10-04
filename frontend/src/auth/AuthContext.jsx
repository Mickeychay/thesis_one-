import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { authApi } from './mockAuthApi.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Restore session on mount.
  useEffect(() => {
    let cancelled = false;
    authApi.getCurrentSession().then((existing) => {
      if (cancelled) return;
      setSession(existing);
      setLoading(false);
    }).catch(() => {
      if (cancelled) return;
      setSession(null);
      setLoading(false);
    });
    return () => { cancelled = true; };
  }, []);

  const login = useCallback(async (credentials) => {
    setError(null);
    try {
      const result = await authApi.login(credentials);
      if (result?.status === '2fa_required') {
        // Caller decides whether to advance to the OTP page.
        return result;
      }
      setSession(result);
      return result;
    } catch (err) {
      setError(err);
      throw err;
    }
  }, []);

  const loginWithOtp = useCallback(async (payload) => {
    setError(null);
    try {
      const result = await authApi.loginWithOtp(payload);
      setSession(result);
      return result;
    } catch (err) {
      setError(err);
      throw err;
    }
  }, []);

  const register = useCallback(async (payload) => {
    setError(null);
    try {
      const result = await authApi.register(payload);
      setSession(result);
      return result;
    } catch (err) {
      setError(err);
      throw err;
    }
  }, []);

  const socialLogin = useCallback(async (payload) => {
    setError(null);
    try {
      const result = await authApi.socialLogin(payload);
      setSession(result);
      return result;
    } catch (err) {
      setError(err);
      throw err;
    }
  }, []);

  const forgotPassword = useCallback(async (payload) => {
    setError(null);
    return authApi.forgotPassword(payload);
  }, []);

  const resetPassword = useCallback(async (payload) => {
    setError(null);
    return authApi.resetPassword(payload);
  }, []);

  const logout = useCallback(async () => {
    await authApi.logout();
    setSession(null);
  }, []);

  const resendOtp = useCallback(async (payload) => {
    return authApi.resendOtp(payload);
  }, []);

  const value = useMemo(() => ({
    session,
    user: session?.user || null,
    isAuthenticated: Boolean(session?.token && session?.user),
    loading,
    error,
    login,
    loginWithOtp,
    register,
    socialLogin,
    forgotPassword,
    resetPassword,
    logout,
    resendOtp,
    validators: authApi.validators,
  }), [session, loading, error, login, loginWithOtp, register, socialLogin, forgotPassword, resetPassword, logout, resendOtp]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside <AuthProvider>');
  }
  return ctx;
}
