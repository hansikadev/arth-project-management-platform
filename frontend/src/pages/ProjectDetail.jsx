import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import KanbanBoard from '../components/KanbanBoard';
import MemberPanel from '../components/MemberPanel';
import ProjectForm from '../components/ProjectForm';
import TaskFilters from '../components/TaskFilters';
import TaskForm from '../components/TaskForm';
import TaskTable from '../components/TaskTable';
import { Avatar, ConfirmDialog, EmptyState, ErrorState, Loader, Modal, Pagination } from '../components/ui';
import { useToast } from '../context/ToastContext';
import useApi from '../hooks/useApi';
import useDebounce from '../hooks/useDebounce';
import { projectService } from '../services/projectService';
import { taskService } from '../services/taskService';
import { getErrorMessage, getStatus } from '../utils/errors';
import { formatDate, pad, swatch } from '../utils/format';

const TABS = [['board', 'Board'], ['list', 'List'], ['members', 'Members']];

export default function ProjectDetail() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const tab = TABS.some(([k]) => k === params.get('tab')) ? params.get('tab') : 'board';

  const project = useApi(() => projectService.get(projectId), [projectId]);
  const p = project.data;

  const [modal, setModal] = useState(null); // 'task' | 'edit' | 'delete'
  const [deleting, setDeleting] = useState(false);
  const [filters, setFilters] = useState({ search: '', status: '', priority: '', page: 1 });
  const search = useDebounce(filters.search);
  const isBoard = tab === 'board';

  const tasks = useApi(
    () => projectService.tasks(projectId, {
      search, priority: filters.priority, sort: isBoard ? 'priority' : 'newest',
      status: isBoard ? '' : filters.status, page: isBoard ? 1 : filters.page, limit: isBoard ? 100 : 10,
    }),
    [projectId, search, filters.priority, filters.status, filters.page, isBoard],
  );
  const [busyId, setBusyId] = useState(null);

  useEffect(() => { if (p) document.title = `${p.name} — ARTH`; }, [p]);

  const refreshAll = useCallback(() => { project.reload({ silent: true }); tasks.reload({ silent: true }); }, [project, tasks]);

  const moveTask = async (task, status) => {
    setBusyId(task.id);
    try {
      const updated = await taskService.patch(task.id, { status });
      tasks.setData((d) => ({ ...d, items: d.items.map((t) => (t.id === updated.id ? updated : t)) }));
      project.reload({ silent: true });
      toast.success(`${task.key} moved to ${status}`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const createTask = async (payload) => {
    const t = await projectService.createTask(projectId, payload);
    toast.success(`${t.key} created`);
    setModal(null);
    refreshAll();
  };

  const updateProject = async (payload) => {
    await projectService.update(projectId, payload);
    toast.success('Project updated');
    setModal(null);
    project.reload({ silent: true });
  };

  const deleteProject = async () => {
    setDeleting(true);
    try {
      await projectService.remove(projectId);
      toast.success(`“${p.name}” deleted`);
      navigate('/projects', { replace: true });
    } catch (err) {
      toast.error(getErrorMessage(err));
      setDeleting(false);
      setModal(null);
    }
  };

  if (project.loading && !p) return <div className="page"><Loader label="Opening project…" /></div>;
  if (project.error) {
    const status = getStatus(project.error);
    return (
      <div className="page">
        <ErrorState
          title={status === 403 ? 'You are not a member of this project' : status === 404 ? 'Project not found' : 'Could not load project'}
          message={status === 403 ? 'Ask the project owner to add you.' : getErrorMessage(project.error)}
          onRetry={status >= 500 || !status ? project.reload : undefined}
        />
        <p className="center"><Link to="/projects" className="btn btn--ghost">← Back to projects</Link></p>
      </div>
    );
  }

  const total = p.task_summary.todo + p.task_summary.in_progress + p.task_summary.completed;
  const seg = (n) => (total ? `${(n / total) * 100}%` : '0%');

  return (
    <div className="page">
      <nav className="crumbs mono"><Link to="/projects">Projects</Link> / <span>P-{pad(p.id, 3)}</span></nav>
      <header className="phead" style={{ '--accent': swatch(p.id) }}>
        <div className="phead__main">
          <span className="kicker">{p.is_owner ? 'You own this project' : `Owned by ${p.owner.name}`}</span>
          <h1>{p.name}</h1>
          <p className="phead__desc">{p.description || <em className="muted">No description yet.</em>}</p>
          <div className="phead__meta">
            <span className="who"><Avatar user={p.owner} size="sm" /> {p.owner.name}</span>
            <span className="mono muted">Created {formatDate(p.created_at)}</span>
            <span className="avatars">{p.members.slice(0, 5).map((m) => <Avatar key={m.user.id} user={m.user} size="sm" />)}
              {p.member_count > 5 && <span className="avatar avatar--sm avatar--more">+{p.member_count - 5}</span>}</span>
          </div>
        </div>
        <div className="phead__side">
          <div className="phead__actions">
            {p.permissions.can_create_tasks && <button className="btn btn--primary" onClick={() => setModal('task')}>＋ New task</button>}
            {p.permissions.can_update && <button className="btn btn--ghost" onClick={() => setModal('edit')}>Edit</button>}
            {p.permissions.can_delete && <button className="btn btn--ghost btn--danger-ghost" onClick={() => setModal('delete')}>Delete</button>}
          </div>
          <div className="split" aria-label="Task breakdown">
            <i className="split--todo" style={{ width: seg(p.task_summary.todo) }} />
            <i className="split--progress" style={{ width: seg(p.task_summary.in_progress) }} />
            <i className="split--done" style={{ width: seg(p.task_summary.completed) }} />
          </div>
          <p className="mono muted split__legend">{p.task_summary.todo} todo · {p.task_summary.in_progress} doing · {p.task_summary.completed} done</p>
        </div>
      </header>

      <div className="tabs" role="tablist">
        {TABS.map(([k, label]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={`tab ${tab === k ? 'is-active' : ''}`}
            onClick={() => setParams(k === 'board' ? {} : { tab: k }, { replace: true })}>
            {label}{k === 'members' && <span className="tab__count mono">{p.member_count}</span>}
          </button>
        ))}
      </div>

      {tab === 'members' ? (
        <MemberPanel project={p} onChanged={(left) => (left ? navigate('/projects', { replace: true }) : refreshAll())} />
      ) : (
        <>
          <TaskFilters value={filters} onChange={setFilters} hideStatus={isBoard} />
          {tasks.loading && !tasks.data && <Loader label="Loading tasks…" />}
          {tasks.error && <ErrorState message={getErrorMessage(tasks.error)} onRetry={tasks.reload} />}
          {tasks.data && (
            tasks.data.total === 0 ? (
              filters.search || filters.priority || filters.status ? (
                <EmptyState title="No tasks match these filters" glyph="⌕">Try clearing the search or filters.</EmptyState>
              ) : (
                <EmptyState title="No tasks yet" glyph="✎"
                  action={p.permissions.can_create_tasks && <button className="btn btn--primary" onClick={() => setModal('task')}>Create the first task</button>}>
                  Break the project into tasks and assign them to members.
                </EmptyState>
              )
            ) : isBoard ? (
              <>
                <KanbanBoard tasks={tasks.data.items} onMove={moveTask} busyId={busyId} />
                <p className="mono muted board__hint">Drag a card you created or are assigned to another column. The server enforces who can move what.</p>
              </>
            ) : (
              <>
                <TaskTable tasks={tasks.data.items} />
                <Pagination page={tasks.data.page} totalPages={tasks.data.total_pages} total={tasks.data.total}
                  limit={tasks.data.limit} onPage={(page) => setFilters((f) => ({ ...f, page }))} />
              </>
            )
          )}
        </>
      )}

      {modal === 'task' && (
        <Modal title="New task" kicker={p.name} onClose={() => setModal(null)} width={640}>
          <TaskForm members={p.members} onSubmit={createTask} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal === 'edit' && (
        <Modal title="Edit project" kicker={`P-${pad(p.id, 3)}`} onClose={() => setModal(null)}>
          <ProjectForm initial={p} submitLabel="Save changes" onSubmit={updateProject} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal === 'delete' && (
        <ConfirmDialog title={`Delete “${p.name}”?`} busy={deleting} confirmLabel="Delete project"
          message={`This permanently deletes the project, its ${p.member_count} membership(s) and all ${p.task_count} task(s).`}
          onConfirm={deleteProject} onCancel={() => setModal(null)} />
      )}
    </div>
  );
}
