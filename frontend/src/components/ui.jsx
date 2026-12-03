// Small, reusable presentational building blocks.
import { useEffect, useRef } from 'react';
import { initials, swatch } from '../utils/format';

export function Spinner({ label = 'Loading' }) {
  return <span className="spinner" role="status" aria-label={label} />;
}

export function Loader({ label = 'Loading…' }) {
  return (
    <div className="loader">
      <div className="loader__bars" aria-hidden><span /><span /><span /></div>
      <p className="mono">{label}</p>
    </div>
  );
}

export function EmptyState({ title, children, action, glyph = '∅' }) {
  return (
    <div className="empty">
      <div className="empty__glyph" aria-hidden>{glyph}</div>
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

export function ErrorState({ title = 'Could not load this', message, onRetry }) {
  return (
    <div className="empty empty--error" role="alert">
      <div className="empty__glyph" aria-hidden>!</div>
      <h3>{title}</h3>
      {message && <p>{message}</p>}
      {onRetry && <button className="btn btn--ghost" onClick={() => onRetry()}>Try again</button>}
    </div>
  );
}

const STATUS_CLASS = { Todo: 'todo', 'In Progress': 'progress', Completed: 'done' };
export function StatusBadge({ status }) {
  return <span className={`badge badge--${STATUS_CLASS[status]}`}><i aria-hidden />{status}</span>;
}

export function PriorityBadge({ priority }) {
  const bars = { High: 3, Medium: 2, Low: 1 }[priority];
  return (
    <span className={`prio prio--${priority?.toLowerCase()}`} title={`${priority} priority`}>
      <span className="prio__bars" aria-hidden>{[1, 2, 3].map((n) => <i key={n} className={n <= bars ? 'on' : ''} />)}</span>
      {priority}
    </span>
  );
}

export function Avatar({ user, size = 'md', title }) {
  if (!user) return <span className={`avatar avatar--${size} avatar--empty`} title="Unassigned">?</span>;
  return (
    <span className={`avatar avatar--${size}`} style={{ background: swatch(user.id) }} title={title || `${user.name} · ${user.email}`}>
      {initials(user.name)}
    </span>
  );
}

export function Field({ label, error, hint, children, htmlFor }) {
  return (
    <div className={`field ${error ? 'field--error' : ''}`}>
      {label && <label htmlFor={htmlFor}>{label}</label>}
      {children}
      {error ? <p className="field__error" role="alert">{error}</p> : hint ? <p className="field__hint">{hint}</p> : null}
    </div>
  );
}

export function Modal({ title, kicker, onClose, children, width = 560 }) {
  const ref = useRef(null);
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    document.addEventListener('keydown', onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    ref.current?.querySelector('input, textarea, select')?.focus();
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = prev; };
  }, [onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} style={{ maxWidth: width }} ref={ref}>
        <header className="modal__head">
          <div>
            {kicker && <span className="kicker">{kicker}</span>}
            <h2>{title}</h2>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close">×</button>
        </header>
        <div className="modal__body">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDialog({ title, message, confirmLabel = 'Delete', onConfirm, onCancel, busy }) {
  return (
    <Modal title={title} kicker="Please confirm" onClose={onCancel} width={440}>
      <p className="confirm__msg">{message}</p>
      <div className="form-actions">
        <button className="btn btn--ghost" onClick={onCancel} disabled={busy}>Cancel</button>
        <button className="btn btn--danger" onClick={onConfirm} disabled={busy}>{busy ? <Spinner /> : confirmLabel}</button>
      </div>
    </Modal>
  );
}

export function Pagination({ page, totalPages, total, limit, onPage }) {
  if (!total) return null;
  const from = (page - 1) * limit + 1;
  const to = Math.min(page * limit, total);
  const pages = [];
  for (let p = Math.max(1, page - 2); p <= Math.min(totalPages, page + 2); p += 1) pages.push(p);
  return (
    <nav className="pager" aria-label="Pagination">
      <span className="mono pager__info">{from}–{to} of {total}</span>
      <div className="pager__btns">
        <button className="pager__btn" disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page">←</button>
        {pages[0] > 1 && <span className="pager__gap">…</span>}
        {pages.map((p) => (
          <button key={p} className={`pager__btn ${p === page ? 'is-active' : ''}`} onClick={() => onPage(p)} aria-current={p === page ? 'page' : undefined}>{p}</button>
        ))}
        {pages[pages.length - 1] < totalPages && <span className="pager__gap">…</span>}
        <button className="pager__btn" disabled={page >= totalPages} onClick={() => onPage(page + 1)} aria-label="Next page">→</button>
      </div>
    </nav>
  );
}

export function Donut({ value = 0, size = 132, stroke = 16, label }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, value));
  return (
    <svg className="donut" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${pct}% ${label || ''}`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--paper-2)" strokeWidth={stroke} />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--lime)" strokeWidth={stroke}
        strokeDasharray={`${(pct / 100) * c} ${c}`} strokeLinecap="butt" transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <circle cx={size / 2} cy={size / 2} r={r + stroke / 2} fill="none" stroke="var(--ink)" strokeWidth="2" />
      <circle cx={size / 2} cy={size / 2} r={r - stroke / 2} fill="none" stroke="var(--ink)" strokeWidth="2" />
      <text x="50%" y="50%" dominantBaseline="central" textAnchor="middle" className="donut__text">{Math.round(pct)}%</text>
    </svg>
  );
}
