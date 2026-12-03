import api, { unwrap } from './api';
import { clean } from './projectService';

export const taskService = {
  list: (params) => unwrap(api.get('/tasks', { params: clean(params) })),
  get: (id) => unwrap(api.get(`/tasks/${id}`)),
  patch: (id, payload) => unwrap(api.patch(`/tasks/${id}`, payload)),
  replace: (id, payload) => unwrap(api.put(`/tasks/${id}`, payload)),
  remove: (id) => unwrap(api.delete(`/tasks/${id}`)),
};
