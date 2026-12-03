import api, { unwrap } from './api';

export const authService = {
  register: (payload) => unwrap(api.post('/auth/register', payload)),
  login: (payload) => unwrap(api.post('/auth/login', payload)),
  logout: () => api.post('/auth/logout'),
  me: () => unwrap(api.get('/auth/me')),
};
