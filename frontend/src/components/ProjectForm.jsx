import { useState } from 'react';
import { getErrorMessage, getFieldErrors } from '../utils/errors';
import { required } from '../utils/validators';
import { Field, Spinner } from './ui';

export default function ProjectForm({ initial, submitLabel = 'Create project', onSubmit, onCancel }) {
  const [form, setForm] = useState({ name: initial?.name || '', description: initial?.description || '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => { setForm((f) => ({ ...f, [k]: e.target.value })); setErrors((er) => ({ ...er, [k]: null })); };

  const submit = async (e) => {
    e.preventDefault();
    const next = { name: required(form.name, 'Name', 3) || (form.name.trim().length > 120 ? 'Keep it under 120 characters' : null) };
    if (form.description.length > 2000) next.description = 'Keep it under 2000 characters';
    setErrors(next);
    if (Object.values(next).some(Boolean)) return;
    setBusy(true); setFormError('');
    try {
      await onSubmit({ name: form.name.trim(), description: form.description.trim() || null });
    } catch (err) {
      setErrors(getFieldErrors(err));
      setFormError(getErrorMessage(err));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      {formError && <div className="alert alert--error">{formError}</div>}
      <Field label="Project name" error={errors.name} htmlFor="p-name">
        <input id="p-name" value={form.name} onChange={set('name')} placeholder="e.g. Website relaunch" maxLength={120} />
      </Field>
      <Field label="Description" error={errors.description} hint="What is this project about? (optional)" htmlFor="p-desc">
        <textarea id="p-desc" rows={4} value={form.description} onChange={set('description')} placeholder="Goals, scope, links…" />
      </Field>
      <div className="form-actions">
        <button type="button" className="btn btn--ghost" onClick={onCancel} disabled={busy}>Cancel</button>
        <button type="submit" className="btn btn--primary" disabled={busy}>{busy ? <Spinner /> : submitLabel}</button>
      </div>
    </form>
  );
}
