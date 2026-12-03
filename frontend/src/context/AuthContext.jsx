import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { SESSION_EXPIRED_EVENT } from '../services/api';
import { authService } from '../services/authService';
import { clearSession, getSession, saveSession } from '../utils/session';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const [session, setSession] = useState(() => getSession());

  // Any 401 on an authenticated call (expired / revoked token) signs the user out.
  useEffect(() => {
    const onExpired = (e) => {
      setSession(null);
      navigate('/login', { replace: true, state: { notice: e.detail || 'Your session has expired. Please log in again.' } });
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, [navigate]);

  // Proactively expire the session client-side when the token's lifetime ends.
  useEffect(() => {
    if (!session) return undefined;
    const ms = new Date(session.expiresAt).getTime() - Date.now();
    const timer = setTimeout(() => window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT)), Math.max(ms, 0));
    return () => clearTimeout(timer);
  }, [session]);

  const login = useCallback(async (email, password) => {
    const data = await authService.login({ email, password });
    const next = { token: data.access_token, user: data.user, expiresAt: data.expires_at };
    saveSession(next);
    setSession(next);
    return data.user;
  }, []);

  const register = useCallback((payload) => authService.register(payload), []);

  const logout = useCallback(async () => {
    try {
      await authService.logout(); // revokes the token server-side
    } catch {
      /* the token may already be invalid; clearing locally is what matters */
    }
    clearSession();
    setSession(null);
    navigate('/login', { replace: true, state: { notice: 'You have been logged out.' } });
  }, [navigate]);

  const value = useMemo(
    () => ({ user: session?.user ?? null, isAuthenticated: Boolean(session), login, register, logout }),
    [session, login, register, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
