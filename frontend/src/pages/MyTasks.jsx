import { useEffect, useState } from 'react';
import TaskFilters from '../components/TaskFilters';
import TaskTable from '../components/TaskTable';
import { EmptyState, ErrorState, Loader, Pagination } from '../components/ui';
import useApi from '../hooks/useApi';
import useDebounce from '../hooks/useDebounce';
import { projectService } from '../services/projectService';
import { taskService } from '../services/taskService';
import { getErrorMessage } from '../utils/errors';

const SORTS = [['newest', 'Newest'], ['updated', 'Recently updated'], ['due_date', 'Due date'], ['priority', 'Priority'], ['title', 'Title A–Z']];

export default function MyTasks() {
  const [filters, setFilters] = useState({ search: '', status: '', priority: '', project_id: '', scope: 'me', sort: 'newest', page: 1, limit: 10 });
  const search = useDebounce(filters.search);
  const { data: projects } = useApi(() => projectService.list(), []);
  const { data, loading, error, reload } = useApi(
    () => taskService.list({
      search, status: filters.status, priority: filters.priority, project_id: filters.project_id,
      assignee: filters.scope === 'me' ? 'me' : filters.scope === 'unassigned' ? 'unassigned' : '',
      sort: filters.sort, page: filters.page, limit: filters.limit,
    }),
    [search, filters.status, filters.priority, filters.project_id, filters.scope, filters.sort, filters.page, filters.limit],
  );
  useEffect(() => { document.title = 'My Tasks — ARTH'; }, []);

  const set = (k) => (e) => setFilters((f) => ({ ...f, [k]: e.target.value, page: 1 }));
  const filtered = filters.search || filters.status || filters.priority || filters.project_id;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="kicker">Across all your projects</span>
          <h1>Tasks</h1>
        </div>
        <div className="seg" role="tablist" aria-label="Task scope">
          {[['me', 'Assigned to me'], ['all', 'Everything I can see'], ['unassigned', 'Unassigned']].map(([k, label]) => (
            <button key={k} role="tab" aria-selected={filters.scope === k} className={filters.scope === k ? 'is-active' : ''}
              onClick={() => setFilters((f) => ({ ...f, scope: k, page: 1 }))}>{label}</button>
          ))}
        </div>
      </header>

      <TaskFilters value={filters} onChange={setFilters}>
        <select value={filters.project_id} onChange={set('project_id')} aria-label="Filter by project">
          <option value="">All projects</option>
          {(projects || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <select value={filters.sort} onChange={set('sort')} aria-label="Sort">
          {SORTS.map(([k, l]) => <option key={k} value={k}>Sort: {l}</option>)}
        </select>
      </TaskFilters>

      {loading && !data && <Loader label="Loading tasks…" />}
      {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}
      {data && data.total === 0 && (
        filtered ? <EmptyState title="No results" glyph="⌕">Nothing matches your search and filters.</EmptyState>
          : <EmptyState title={filters.scope === 'me' ? 'Nothing assigned to you' : 'No tasks here'} glyph="☕">
              {filters.scope === 'me' ? 'Enjoy the calm — or switch to “Everything I can see”.' : 'Tasks from your projects will appear here.'}
            </EmptyState>
      )}
      {data && data.total > 0 && (
        <div className={loading ? 'is-refreshing' : ''}>
          <TaskTable tasks={data.items} showProject />
          <div className="table-foot">
            <label className="mono muted per-page">Rows
              <select value={filters.limit} onChange={(e) => setFilters((f) => ({ ...f, limit: Number(e.target.value), page: 1 }))}>
                {[10, 20, 50].map((n) => <option key={n}>{n}</option>)}
              </select>
            </label>
            <Pagination page={data.page} totalPages={data.total_pages} total={data.total} limit={data.limit}
              onPage={(page) => setFilters((f) => ({ ...f, page }))} />
          </div>
        </div>
      )}
    </div>
  );
}
