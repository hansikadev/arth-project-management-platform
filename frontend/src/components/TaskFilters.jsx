import { PRIORITIES, STATUSES } from '../utils/validators';

/** Search + status + priority (+ optional extra controls). Controlled by the parent. */
export default function TaskFilters({ value, onChange, hideStatus, children }) {
  const set = (k) => (e) => onChange({ ...value, [k]: e.target.value, page: 1 });
  const active = value.search || value.status || value.priority;
  return (
    <div className="filters">
      <label className="search">
        <span aria-hidden>⌕</span>
        <input type="search" placeholder="Search title or description…" value={value.search || ''} onChange={set('search')} aria-label="Search tasks" />
      </label>
      {!hideStatus && (
        <select value={value.status || ''} onChange={set('status')} aria-label="Filter by status">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      )}
      <select value={value.priority || ''} onChange={set('priority')} aria-label="Filter by priority">
        <option value="">All priorities</option>
        {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
      </select>
      {children}
      {active && (
        <button className="btn btn--link" onClick={() => onChange({ ...value, search: '', status: '', priority: '', page: 1 })}>
          Clear
        </button>
      )}
    </div>
  );
}
