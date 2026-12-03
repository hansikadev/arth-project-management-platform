import { Link } from 'react-router-dom';
import ProjectCard from '../components/ProjectCard';
import { Avatar, Donut, EmptyState, ErrorState, Loader, StatusBadge } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import useApi from '../hooks/useApi';
import { dashboardService } from '../services/dashboardService';
import { getErrorMessage } from '../utils/errors';
import { dueLabel, greeting, relativeTime } from '../utils/format';

const STAT_TILES = [
  { key: 'total_projects', label: 'Total projects', tone: 'paper', note: (s) => `${s.owned_projects} owned by you` },
  { key: 'active_projects', label: 'Active projects', tone: 'blue', note: () => 'with open tasks' },
  { key: 'total_tasks', label: 'Total tasks', tone: 'paper', note: (s) => `${s.todo_tasks} todo · ${s.in_progress_tasks} doing` },
  { key: 'completed_tasks', label: 'Completed', tone: 'lime', note: (s) => `${s.completion_rate}% done` },
  { key: 'pending_tasks', label: 'Pending', tone: 'tomato', note: (s) => (s.overdue_tasks ? `${s.overdue_tasks} overdue` : 'none overdue') },
];

export default function Dashboard() {
  const { user } = useAuth();
  const { data: s, loading, error, reload } = useApi(() => dashboardService.stats(), []);
  const firstName = user?.name?.split(' ')[0];

  return (
    <div className="page">
      <header className="hero">
        <span className="kicker">{new Date().toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })}</span>
        <h1>{greeting()}, <span className="hl">{firstName}</span>.</h1>
        {s && <p className="hero__sub">
          You have <b>{s.my_open_tasks}</b> open task{s.my_open_tasks === 1 ? '' : 's'} assigned to you
          {s.overdue_tasks ? <> and <b className="text-danger">{s.overdue_tasks} overdue</b> across your projects</> : null}.
        </p>}
      </header>

      {loading && <Loader label="Crunching your numbers…" />}
      {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}

      {s && (
        <>
          <section className="stats" aria-label="Summary">
            {STAT_TILES.map((t, i) => (
              <div key={t.key} className={`stat stat--${t.tone}`}>
                <span className="stat__n mono">{String(i + 1).padStart(2, '0')}</span>
                <span className="stat__label">{t.label}</span>
                <strong className="stat__value">{s[t.key]}</strong>
                <span className="stat__note mono">{t.note(s)}</span>
              </div>
            ))}
          </section>

          {s.total_projects === 0 ? (
            <EmptyState title="Your ledger is empty" glyph="＋"
              action={<Link to="/projects?new=1" className="btn btn--primary">Create your first project</Link>}>
              Create a project, invite teammates and start tracking tasks.
            </EmptyState>
          ) : (
            <div className="dash-grid">
              <section className="panel panel--progress">
                <header className="panel__head"><h2>Progress</h2></header>
                <div className="progress-box">
                  <Donut value={s.completion_rate} label="completed" />
                  <ul className="legend">
                    <li><i className="sw sw--todo" />Todo <b>{s.todo_tasks}</b></li>
                    <li><i className="sw sw--progress" />In progress <b>{s.in_progress_tasks}</b></li>
                    <li><i className="sw sw--done" />Completed <b>{s.completed_tasks}</b></li>
                  </ul>
                </div>
                <h3 className="subhead">Open work by priority</h3>
                <div className="prio-bars">
                  {['High', 'Medium', 'Low'].map((p) => {
                    const max = Math.max(1, ...Object.values(s.tasks_by_priority));
                    return (
                      <div key={p} className={`pbar pbar--${p.toLowerCase()}`}>
                        <span>{p}</span>
                        <div className="pbar__track"><i style={{ width: `${(s.tasks_by_priority[p] / max) * 100}%` }} /></div>
                        <b className="mono">{s.tasks_by_priority[p]}</b>
                      </div>
                    );
                  })}
                </div>
              </section>

              <section className="panel panel--tasks">
                <header className="panel__head"><h2>Recent activity</h2><Link to="/my-tasks" className="btn btn--link">All tasks →</Link></header>
                {s.recent_tasks.length === 0 ? (
                  <p className="muted">No tasks yet. Open a project and add one.</p>
                ) : (
                  <ul className="feed">
                    {s.recent_tasks.map((t) => (
                      <li key={t.id}>
                        <Link to={`/tasks/${t.id}`} className="feed__item">
                          <Avatar user={t.assignee} size="sm" />
                          <div className="feed__main">
                            <b>{t.title}</b>
                            <small className="mono">{t.key} · {t.project.name} · updated {relativeTime(t.updated_at)}</small>
                          </div>
                          <div className="feed__side">
                            <StatusBadge status={t.status} />
                            {t.due_date && <small className={`mono ${t.is_overdue ? 'text-danger' : 'muted'}`}>{dueLabel(t.due_date)}</small>}
                          </div>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="panel panel--wide">
                <header className="panel__head"><h2>Recent projects</h2><Link to="/projects" className="btn btn--link">All projects →</Link></header>
                <div className="pgrid pgrid--compact">
                  {s.recent_projects.map((p) => <ProjectCard key={p.id} project={p} />)}
                </div>
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
