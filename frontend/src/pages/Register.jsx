import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { ErrorBanner } from '../components/Common.jsx';

export default function Register() {
  const nav = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [loading, setLoading] = useState(false);

  function validate() {
    const e = {};
    if (!form.name.trim()) e.name = 'Name is required';
    if (!form.email.includes('@')) e.email = 'Valid email required';
    if (form.password.length < 6) e.password = 'Password must be at least 6 characters';
    return e;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }
    setErrors({});
    setServerError('');
    setLoading(true);
    try {
      await api.register(form.name, form.email, form.password);
      nav('/login');
    } catch (err) {
      setServerError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const set = (k) => (e) => setForm(f => ({ ...f, [k]: e.target.value }));

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1 className="auth-title">Create Account</h1>
        <ErrorBanner error={serverError} />
        <form onSubmit={handleSubmit}>
          {[['name', 'Full Name', 'text'], ['email', 'Email', 'email'], ['password', 'Password', 'password']].map(([k, label, type]) => (
            <div className="form-group" key={k}>
              <label>{label}</label>
              <input className="form-control" type={type} value={form[k]} onChange={set(k)} />
              {errors[k] && <div className="form-error">{errors[k]}</div>}
            </div>
          ))}
          <button className="btn btn-primary w-full" disabled={loading}>
            {loading ? 'Creating…' : 'Create Account'}
          </button>
        </form>
        <p className="text-sm text-muted mt-2" style={{ textAlign: 'center' }}>
          Have an account? <Link className="link" to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
