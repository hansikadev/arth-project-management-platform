import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Field, Spinner } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import AuthLayout from '../layouts/AuthLayout';
import { getErrorMessage } from '../utils/errors';
import { validateEmail } from '../utils/validators';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: location.state?.email || '', password: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);
  const notice = location.state?.notice;

  const set = (k) => (e) => { setForm((f) => ({ ...f, [k]: e.target.value })); setErrors((er) => ({ ...er, [k]: null })); };

  const submit = async (e) => {
    e.preventDefault();
    const next = { email: validateEmail(form.email), password: form.password ? null : 'Password is required' };
    setErrors(next);
    if (next.email || next.password) return;
    setBusy(true); setFormError('');
    try {
      await login(form.email.trim().toLowerCase(), form.password);
      navigate(location.state?.from?.pathname || '/', { replace: true });
    } catch (err) {
      setFormError(getErrorMessage(err, 'Login failed.'));
      setBusy(false);
    }
  };

  return (
    <AuthLayout title="Welcome back." subtitle="Log in">
      {notice && !formError && <div className="alert alert--info">{notice}</div>}
      {formError && <div className="alert alert--error" role="alert">{formError}</div>}
      <form onSubmit={submit} noValidate>
        <Field label="Email" error={errors.email} htmlFor="email">
          <input id="email" type="email" autoComplete="email" value={form.email} onChange={set('email')} placeholder="you@company.com" autoFocus />
        </Field>
        <Field label="Password" error={errors.password} htmlFor="password">
          <input id="password" type="password" autoComplete="current-password" value={form.password} onChange={set('password')} placeholder="••••••••" />
        </Field>
        <button className="btn btn--primary btn--block btn--lg" disabled={busy}>{busy ? <Spinner /> : 'Log in →'}</button>
      </form>
      <p className="auth__switch">New here? <Link to="/register">Create an account</Link></p>
    </AuthLayout>
  );
}
