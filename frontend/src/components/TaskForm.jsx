import { useState } from 'react';
import { getErrorMessage, getFieldErrors } from '../utils/errors';
import { todayISO } from '../utils/format';
import { PRIORITIES, required } from '../utils/validators';
import { Field, Spinner } from './ui';

/** Used for both creating and editing a task. `members` feeds the assignee picker. */
export default function TaskForm({ initial, members = [], submitLabel = 'Create task', onSubmit, onCancel, isEdit }) {
  const [form, setForm] = useState({
    title: initial?.title || '',
    description: initial?.description || '',
    assignee_id: initial?.assignee?.id ? String(initial.assignee.id) : '',
    priority: initial?.priority || 'Medium',
    due_date: initial?.due_date || '',
  });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => { setForm((f) => ({ ...f, [k]: e.target.value })); setErrors((er) => ({ ...er, [k]: null })); };

  const validate = () => {
    const next = { title: required(form.title, 'Title', 3) };
    if (form.title.trim().length > 200) next.title = 'Keep the title under 200 characters';
    const dueChanged = form.due_date !== (initial?.due_date || '');
    if (form.due_date && dueChanged && form.due_date < todayISO()) next.due_date = 'Due date cannot be in the past';
    return next;
  };

  const submit = async (e) => {
    e.preventDefault();
    const next = validate();
    setErrors(next);
    if (Object.values(next).some(Boolean)) return;
    setBusy(true); setFormError('');
    const payload = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
      priority: form.priority,
      due_date: form.due_date || null,
    };
    try {
      await onSubmit(payload);
    } catch (err) {
      setErrors(getFieldErrors(err));
      setFormError(getErrorMessage(err));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      {formError && <div className="alert alert--error">{formError}</div>}
      <Field label="Title" error={errors.title} htmlFor="t-title">
        <input id="t-title" value={form.title} onChange={set('title')} placeholder="What needs to happen?" maxLength={200} />
      </Field>
      <Field label="Description" error={errors.description} htmlFor="t-desc"
        hint="Required before the task can be marked Completed.">
        <textarea id="t-desc" rows={4} value={form.description} onChange={set('description')} placeholder="Context, acceptance criteria, links…" />
      </Field>
      <div className="grid-3">
        <Field label="Assignee" error={errors.assignee_id} htmlFor="t-assignee">
          <select id="t-assignee" value={form.assignee_id} onChange={set('assignee_id')}>
            <option value="">Unassigned</option>
            {members.map((m) => <option key={m.user.id} value={m.user.id}>{m.user.name}</option>)}
          </select>
        </Field>
        <Field label="Priority" error={errors.priority} htmlFor="t-priority">
          <select id="t-priority" value={form.priority} onChange={set('priority')}>
            {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
          </select>
        </Field>
        <Field label="Due date" error={errors.due_date} htmlFor="t-due">
          <input id="t-due" type="date" value={form.due_date} min={isEdit ? undefined : todayISO()} onChange={set('due_date')} />
        </Field>
      </div>
      <div className="form-actions">
        <button type="button" className="btn btn--ghost" onClick={onCancel} disabled={busy}>Cancel</button>
        <button type="submit" className="btn btn--primary" disabled={busy}>{busy ? <Spinner /> : submitLabel}</button>
      </div>
    </form>
  );
}
