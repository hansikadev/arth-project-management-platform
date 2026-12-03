import { Link } from 'react-router-dom';
import { dueLabel } from '../utils/format';
import { Avatar, PriorityBadge, StatusBadge } from './ui';

export default function TaskTable({ tasks, showProject }) {
  return (
    <div className="table-wrap">
      <table className="ttable">
        <thead>
          <tr>
            <th>Key</th>
            <th>Task</th>
            {showProject && <th>Project</th>}
            <th>Status</th>
            <th>Priority</th>
            <th>Assignee</th>
            <th>Due</th>
          </tr>
        </thead>
        <tbody>
          {tasks.map((t) => (
            <tr key={t.id}>
              <td className="mono muted">{t.key}</td>
              <td className="ttable__title">
                <Link to={`/tasks/${t.id}`}>{t.title}</Link>
                {t.description && <span className="ttable__desc">{t.description}</span>}
              </td>
              {showProject && <td><Link className="chip" to={`/projects/${t.project.id}`}>{t.project.name}</Link></td>}
              <td><StatusBadge status={t.status} /></td>
              <td><PriorityBadge priority={t.priority} /></td>
              <td>
                <span className="who"><Avatar user={t.assignee} size="sm" /> <span>{t.assignee?.name || 'Unassigned'}</span></span>
              </td>
              <td className={`mono ${t.is_overdue ? 'text-danger' : ''}`}>{dueLabel(t.due_date) || '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
