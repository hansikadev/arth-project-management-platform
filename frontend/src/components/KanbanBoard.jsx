import { useState } from 'react';
import { STATUSES } from '../utils/validators';
import TaskCard from './TaskCard';

const COLUMN_META = {
  Todo: { cls: 'todo', hint: 'Ready to pick up' },
  'In Progress': { cls: 'progress', hint: 'Being worked on' },
  Completed: { cls: 'done', hint: 'Needs assignee, description & due date' },
};

/** Three-column board. Dropping a card asks the backend to change status; the UI only
 * moves the card after the server accepts (completion policy is enforced server-side). */
export default function KanbanBoard({ tasks, onMove, busyId }) {
  const [dragging, setDragging] = useState(null);
  const [over, setOver] = useState(null);

  const drop = (status) => (e) => {
    e.preventDefault();
    setOver(null);
    const task = tasks.find((t) => String(t.id) === e.dataTransfer.getData('text/plain'));
    setDragging(null);
    if (task && task.status !== status) onMove(task, status);
  };

  return (
    <div className="board">
      {STATUSES.map((status) => {
        const items = tasks.filter((t) => t.status === status);
        const meta = COLUMN_META[status];
        const canDrop = dragging && dragging.status !== status;
        return (
          <section
            key={status}
            className={`col col--${meta.cls} ${over === status && canDrop ? 'is-over' : ''}`}
            onDragOver={(e) => { if (canDrop) { e.preventDefault(); setOver(status); } }}
            onDragLeave={() => setOver((o) => (o === status ? null : o))}
            onDrop={drop(status)}
            aria-label={`${status} column`}
          >
            <header className="col__head">
              <h3><i aria-hidden />{status}</h3>
              <span className="col__count mono">{items.length}</span>
            </header>
            <p className="col__hint mono">{meta.hint}</p>
            <div className="col__list">
              {items.map((t) => (
                <TaskCard key={t.id} task={t} busy={busyId === t.id} draggable={t.permissions.can_update}
                  onDragStart={setDragging} onDragEnd={() => { setDragging(null); setOver(null); }} />
              ))}
              {!items.length && <div className="col__empty">Drop tasks here</div>}
            </div>
          </section>
        );
      })}
    </div>
  );
}
