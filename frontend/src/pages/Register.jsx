import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Field, Spinner } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import AuthLayout from '../layouts/AuthLayout';
import { getErrorMessage, getFieldErrors } from '../utils/errors';
import { required, validateEmail, validatePassword } from '../utils/validators';

export default function Register() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => { setForm((f) => ({ ...f, [k]: e.target.value })); setErrors((er) => ({ ...er, [k]: null })); };

  const strength = (() => {
    const p = form.password;
    let s = 0;
    if (p.length >= 8) s += 1;
    if (/[A-Za-z]/.test(p) && /\d/.test(p)) s += 1;
    if (p.length >= 12 || /[^A-Za-z0-9]/.test(p)) s += 1;
    return s;
  })();

  const submit = async (e) => {
    e.preventDefault();
    const next = {
      name: required(form.name, 'Name', 2),
      email: validateEmail(form.email),
      password: validatePassword(form.password),
      confirm: form.confirm !== form.password ? 'Passwords do not match' : null,
    };
    setErrors(next);
    if (Object.values(next).some(Boolean)) return;
    setBusy(true); setFormError('');
    try {
      const email = form.email.trim().toLowerCase();
      await register({ name: form.name.trim(), email, password: form.password });
      toast.success('Account created — log in to continue.');
      navigate('/login', { state: { email, notice: 'Account created. Log in with your new credentials.' } });
    } catch (err) {
      setErrors(getFieldErrors(err));
      setFormError(getErrorMessage(err, 'Registration failed.'));
      setBusy(false);
    }
  };

  return (
    <AuthLayout title="Open a ledger." subtitle="Create account">
      {formError && <div className="alert alert--error" role="alert">{formError}</div>}
      <form onSubmit={submit} noValidate>
        <Field label="Full name" error={errors.name} htmlFor="name">
          <input id="name" autoComplete="name" value={form.name} onChange={set('name')} placeholder="Ada Lovelace" autoFocus />
        </Field>
        <Field label="Email" error={errors.email} htmlFor="email">
          <input id="email" type="email" autoComplete="email" value={form.email} onChange={set('email')} placeholder="you@company.com" />
        </Field>
        <div className="grid-2">
          <Field label="Password" error={errors.password} htmlFor="password" hint="8+ chars, a letter & a number">
            <input id="password" type="password" autoComplete="new-password" value={form.password} onChange={set('password')} />
          </Field>
          <Field label="Confirm password" error={errors.confirm} htmlFor="confirm">
            <input id="confirm" type="password" autoComplete="new-password" value={form.confirm} onChange={set('confirm')} />
          </Field>
        </div>
        <div className="strength" aria-hidden>
          {[1, 2, 3].map((n) => <i key={n} className={n <= strength ? `on s${strength}` : ''} />)}
        </div>
        <button className="btn btn--primary btn--block btn--lg" disabled={busy}>{busy ? <Spinner /> : 'Create account →'}</button>
      </form>
      <p className="auth__switch">Already have an account? <Link to="/login">Log in</Link></p>
    </AuthLayout>
  );
}
