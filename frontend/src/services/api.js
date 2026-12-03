import axios from 'axios';
import { clearSession, getSession } from '../utils/session';

export const SESSION_EXPIRED_EVENT = 'arth:session-expired';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const session = getSession();
  if (session?.token) config.headers.Authorization = `Bearer ${session.token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const hadSession = Boolean(error.config?.headers?.Authorization);
    if (error.response?.status === 401 && hadSession) {
      clearSession();
      window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT, { detail: error.response.data?.message }));
    }
    return Promise.reject(error);
  },
);

/** Every success response is {success, message, data}; return just data. */
export const unwrap = (promise) => promise.then((res) => res.data.data);

export default api;
