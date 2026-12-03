// Session persistence. The JWT is kept in localStorage so a refresh keeps you signed in;
// the trade-off (XSS exposure) is mitigated by short-lived tokens + server-side revocation
// on logout. See README "Authentication".
const KEY = 'arth.session';

export function getSession() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const session = JSON.parse(raw);
    if (!session?.token || new Date(session.expiresAt) <= new Date()) {
      localStorage.removeItem(KEY);
      return null;
    }
    return session;
  } catch {
    localStorage.removeItem(KEY);
    return null;
  }
}

export function saveSession({ token, user, expiresAt }) {
  localStorage.setItem(KEY, JSON.stringify({ token, user, expiresAt }));
}

export function clearSession() {
  localStorage.removeItem(KEY);
}
