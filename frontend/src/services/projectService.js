import api, { unwrap } from './api';

const clean = (params) => Object.fromEntries(Object.entries(params || {}).filter(([, v]) => v !== '' && v != null));

export const projectService = {
  list: (search) => unwrap(api.get('/projects', { params: clean({ search }) })),
  get: (id) => unwrap(api.get(`/projects/${id}`)),
  create: (payload) => unwrap(api.post('/projects', payload)),
  update: (id, payload) => unwrap(api.put(`/projects/${id}`, payload)),
  remove: (id) => unwrap(api.delete(`/projects/${id}`)),

  members: (id) => unwrap(api.get(`/projects/${id}/members`)),
  addMember: (id, email) => unwrap(api.post(`/projects/${id}/members`, { email })),
  removeMember: (id, userId) => unwrap(api.delete(`/projects/${id}/members/${userId}`)),

  tasks: (id, params) => unwrap(api.get(`/projects/${id}/tasks`, { params: clean(params) })),
  createTask: (id, payload) => unwrap(api.post(`/projects/${id}/tasks`, payload)),
};

export { clean };
