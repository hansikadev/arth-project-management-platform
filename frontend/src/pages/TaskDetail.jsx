import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import TaskForm from '../components/TaskForm';
import { Avatar, ConfirmDialog, ErrorState, Loader, Modal, PriorityBadge, Spinner, StatusBadge } from '../components/ui';
import { useToast } from '../context/ToastContext';
import useApi from '../hooks/useApi';
import { projectService } from '../services/projectService';
import { taskService } from '../services/taskService';
import { getErrorCode, getErrorMessage, getStatus } from '../utils/errors';
import { dueLabel, formatDate, formatDateTime, relativeTime } from '../utils/format';
import { STATUSES } from '../utils/validators';

export default function TaskDetail() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const { data: task, loading, error, reload, setData } = useApi(() => taskService.get(taskId), [taskId]);
  const [members, setMembers] = useState([]);
  const [statusBusy, setStatusBusy] = useState(null);
  const [policyError, setPolicyError] = useState(null);
  const [modal, setModal] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (task) document.title = `${task.key} ${task.title} — ARTH`;
    if (task?.permissions.can_update && !members.length) {
      projectService.members(task.project.id).then(setMembers).catch(() => {});
    }
  }, [task, members.length]);

  const changeStatus = async (status) => {
    if (status === task.status) return;
    setStatusBusy(status); setPolicyError(null);
    try {
      const updated = await taskService.patch(task.id, { status });
      setData(updated); // update the UI only after the server accepts the change
      toast.success(`Moved to ${status}`);
    } catch (err) {
      if (getErrorCode(err) === 'policy_violation') {
        setPolicyError(err.response.data.error.details?.reasons || [getErrorMessage(err)]);
      } else {
        toast.error(getErrorMessage(err));
      }
    } finally {
      setStatusBusy(null);
    }
  };

  const save = async (payload) => {
    const updated = await taskService.patch(task.id, payload);
    setData(updated); setModal(null); setPolicyError(null);
    toast.success('Task updated');
  };

  const remove = async () => {
    setDeleting(true);
    try {
      await taskService.remove(task.id);
      toast.success(`${task.key} deleted`);
      navigate(`/projects/${task.project.id}`, { replace: true });
    } catch (err) {
      toast.error(getErrorMessage(err));
      setDeleting(false); setModal(null);
    }
  };

  if (loading && !task) return <div className="page"><Loader label="Loading task…" /></div>;
  if (error) {
    const status = getStatus(error);
    return (
      <div className="page">
        <ErrorState title={status === 403 ? 'No access to this task' : status === 404 ? 'Task not found' : 'Could not load task'}
          message={getErrorMessage(error)} onRetry={!status || status >= 500 ? reload : undefined} />
        <p className="center"><Link to="/my-tasks" className="btn btn--ghost">← Back to tasks</Link></p>
      </div>
    );
  }

  const { can_update: canUpdate, can_delete: canDelete } = task.permissions;
  const readiness = [
    ['Assignee', Boolean(task.assignee)],
    ['Description', Boolean(task.description)],
    ['Due date', Boolean(task.due_date)],
  ];

  return (
    <div className="page page--narrow">
      <nav className="crumbs mono">
        <Link to="/projects">Projects</Link> / <Link to={`/projects/${task.project.id}`}>{task.project.name}</Link> / <span>{task.key}</span>
      </nav>

      <article className={`tdetail tdetail--${task.priority.toLowerCase()}`}>
        <header className="tdetail__head">
          <div>
            <span className="kicker">{task.key}</span>
            <h1>{task.title}</h1>
            <div className="tdetail__badges">
              <StatusBadge status={task.status} /> <PriorityBadge priority={task.priority} />
              {task.is_overdue && <span className="tag tag--danger">Overdue</span>}
            </div>
          </div>
          <div className="tdetail__actions">
            {canUpdate && <button className="btn btn--primary" onClick={() => setModal('edit')}>Edit task</button>}
            {canDelete && <button className="btn btn--ghost btn--danger-ghost" onClick={() => setModal('delete')}>Delete</button>}
          </div>
        </header>

        <section className="status-ctl" aria-label="Status">
          <span className="mono label">Status</span>
          <div className="seg seg--status" role="radiogroup">
            {STATUSES.map((s) => (
              <button key={s} role="radio" aria-checked={task.status === s} disabled={!canUpdate || Boolean(statusBusy)}
                className={`${task.status === s ? 'is-active' : ''} st-${s === 'Todo' ? 'todo' : s === 'Completed' ? 'done' : 'progress'}`}
                onClick={() => changeStatus(s)}>
                {statusBusy === s ? <Spinner /> : s}
              </button>
            ))}
          </div>
          {!canUpdate && <p className="note">Read-only — only the task’s creator or assignee can change it.</p>}
          {policyError && (
            <div className="alert alert--error" role="alert">
              <b>Can’t complete this task yet.</b>
              <ul>{policyError.map((r) => <li key={r}>{r}</li>)}</ul>
              {canUpdate && <button className="btn btn--link" onClick={() => setModal('edit')}>Fill in the missing details →</button>}
            </div>
          )}
        </section>

        <div className="tdetail__grid">
          <section className="tdetail__desc">
            <h2 className="subhead">Description</h2>
            {task.description ? <p className="prose">{task.description}</p> : <p className="muted"><em>No description.</em></p>}
          </section>

          <aside className="facts">
            <dl>
              <div><dt>Assignee</dt><dd className="who"><Avatar user={task.assignee} size="sm" /> {task.assignee?.name || 'Unassigned'}</dd></div>
              <div><dt>Creator</dt><dd className="who"><Avatar user={task.creator} size="sm" /> {task.creator.name}</dd></div>
              <div><dt>Project</dt><dd><Link to={`/projects/${task.project.id}`}>{task.project.name}</Link></dd></div>
              <div><dt>Due</dt><dd className={task.is_overdue ? 'text-danger' : ''}>{task.due_date ? `${formatDate(task.due_date)} · ${dueLabel(task.due_date)}` : '—'}</dd></div>
              <div><dt>Created</dt><dd title={formatDateTime(task.created_at)}>{formatDateTime(task.created_at)}</dd></div>
              <div><dt>Updated</dt><dd title={formatDateTime(task.updated_at)}>{relativeTime(task.updated_at)}</dd></div>
            </dl>
            {task.status !== 'Completed' && (
              <div className="readiness">
                <span className="mono label">Ready to complete?</span>
                <ul>{readiness.map(([k, ok]) => <li key={k} className={ok ? 'ok' : 'no'}><i aria-hidden>{ok ? '✓' : '·'}</i>{k}</li>)}</ul>
              </div>
            )}
          </aside>
        </div>
      </article>

      {modal === 'edit' && (
        <Modal title="Edit task" kicker={task.key} onClose={() => setModal(null)} width={640}>
          <TaskForm initial={task} members={members} isEdit submitLabel="Save changes" onSubmit={save} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal === 'delete' && (
        <ConfirmDialog title={`Delete ${task.key}?`} message={`“${task.title}” will be permanently removed.`}
          busy={deleting} onConfirm={remove} onCancel={() => setModal(null)} />
      )}
    </div>
  );
}
