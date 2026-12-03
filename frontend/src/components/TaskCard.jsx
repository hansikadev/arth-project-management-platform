import { Link } from 'react-router-dom';
import { dueLabel } from '../utils/format';
import { Avatar, PriorityBadge } from './ui';

export default function TaskCard({ task, draggable, onDragStart, onDragEnd, busy }) {
  return (
    <article
      className={`ticket ticket--${task.priority.toLowerCase()} ${busy ? 'is-busy' : ''} ${draggable ? 'is-draggable' : ''}`}
      draggable={draggable}
      onDragStart={(e) => { e.dataTransfer.setData('text/plain', String(task.id)); e.dataTransfer.effectAllowed = 'move'; onDragStart?.(task); }}
      onDragEnd={() => onDragEnd?.()}
      title={draggable ? 'Drag to another column to change status' : 'Only the creator or assignee can move this task'}
    >
      <div className="ticket__top">
        <span className="mono muted">{task.key}</span>
        <PriorityBadge priority={task.priority} />
      </div>
      <Link to={`/tasks/${task.id}`} className="ticket__title">{task.title}</Link>
      {task.description && <p className="ticket__desc">{task.description}</p>}
      <div className="ticket__foot">
        <span className={`mono ticket__due ${task.is_overdue ? 'text-danger' : ''}`}>{dueLabel(task.due_date) || 'No due date'}</span>
        <Avatar user={task.assignee} size="sm" />
      </div>
    </article>
  );
}
