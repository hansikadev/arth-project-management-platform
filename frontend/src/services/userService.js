import api, { unwrap } from './api';

export const userService = {
  search: (q) => unwrap(api.get('/users/search', { params: { q } })),
};
