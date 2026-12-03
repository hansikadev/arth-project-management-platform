const dateFmt = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
const shortFmt = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short' });
const dateTimeFmt = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });

const parse = (value) => {
  if (!value) return null;
  // Plain dates ("2026-12-03") are calendar days, not UTC instants.
  return /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T00:00:00`) : new Date(value);
};

export const formatDate = (v) => (v ? dateFmt.format(parse(v)) : '—');
export const formatShortDate = (v) => (v ? shortFmt.format(parse(v)) : '—');
export const formatDateTime = (v) => (v ? dateTimeFmt.format(parse(v)) : '—');

export function relativeTime(value) {
  if (!value) return '';
  const secs = Math.round((parse(value).getTime() - Date.now()) / 1000);
  const abs = Math.abs(secs);
  if (abs < 45) return 'just now';
  const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: 'auto' });
  const table = [['minute', 60, 3600], ['hour', 3600, 86400], ['day', 86400, 604800], ['week', 604800, 2629800], ['month', 2629800, 31557600]];
  for (const [unit, size, limit] of table) {
    if (abs < limit) return rtf.format(Math.round(secs / size), unit);
  }
  return rtf.format(Math.round(secs / 31557600), 'year');
}

export function dueLabel(dueDate) {
  if (!dueDate) return null;
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const days = Math.round((parse(dueDate) - today) / 86400000);
  if (days === 0) return 'Due today';
  if (days === 1) return 'Due tomorrow';
  if (days === -1) return 'Due yesterday';
  if (days < 0) return `${-days}d overdue`;
  if (days < 14) return `Due in ${days}d`;
  return `Due ${formatShortDate(dueDate)}`;
}

export const todayISO = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

export const initials = (name = '') =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join('') || '?';

const SWATCHES = ['#FF5B3A', '#D4F34A', '#3B5BFF', '#FFC93C', '#9ED8FF', '#C9B6FF', '#FF9EC7', '#5CE1B5'];
export const swatch = (seed = 0) => SWATCHES[Math.abs(Number(seed) || 0) % SWATCHES.length];

export const pad = (n, size = 2) => String(n).padStart(size, '0');

export function greeting() {
  const h = new Date().getHours();
  if (h < 5) return 'Working late';
  if (h < 12) return 'Good morning';
  if (h < 17) return 'Good afternoon';
  return 'Good evening';
}
