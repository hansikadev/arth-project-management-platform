import api, { unwrap } from './api';

export const dashboardService = {
  stats: () => unwrap(api.get('/dashboard/stats')),
};
