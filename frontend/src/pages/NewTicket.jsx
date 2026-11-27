import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, ErrorBanner } from '../components/Common.jsx';

const CATEGORIES = ['Electronics', 'Clothing', 'Books', 'Accessories', 'Furniture', 'Food', 'Sports', 'Other'];
const PRIORITIES = ['low', 'medium', 'high', 'urgent'];

export default function NewTicket() {
  const nav = useNavigate();
  const [orders, setOrders] = useState([]);
  const [form, setForm] = useState({ subject: '', description: '', category: 'Electronics', priority: 'medium', order_id: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [loading, setLoading] = useState(false);
  const [ordersLoading, setOrdersLoading] = useState(true);

  useEffect(() => {
    api.listOrders().then(setOrders).catch(() => {}).finally(() => setOrdersLoading(false));
  }, []);

  function validate() {
    const e = {};
    if (!form.subject.trim()) e.subject = 'Subject is required';
    if (!form.description.trim()) e.description = 'Description is required';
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
      const payload = { ...form, order_id: form.order_id ? parseInt(form.order_id) : null };
      const ticket = await api.createTicket(payload);
      nav(`/tickets/${ticket.id}/chat`);
    } catch (err) {
      setServerError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const set = (k) => (e) => setForm(f => ({ ...f, [k]: e.target.value }));

  return (
    <div>
      <h1 className="page-title">New Support Ticket</h1>
      <div className="card" style={{ maxWidth: 600 }}>
        <ErrorBanner error={serverError} />
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Subject</label>
            <input className="form-control" value={form.subject} onChange={set('subject')} placeholder="Brief description of issue" />
            {errors.subject && <div className="form-error">{errors.subject}</div>}
          </div>
          <div className="grid-2">
            <div className="form-group">
              <label>Category</label>
              <select className="form-control" value={form.category} onChange={set('category')}>
                {CATEGORIES.map(c => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Priority</label>
              <select className="form-control" value={form.priority} onChange={set('priority')}>
                {PRIORITIES.map(p => <option key={p}>{p}</option>)}
              </select>
            </div>
          </div>
          <div className="form-group">
            <label>Related Order (optional)</label>
            <select className="form-control" value={form.order_id} onChange={set('order_id')}>
              <option value="">— None —</option>
              {!ordersLoading && orders.map(o => (
                <option key={o.id} value={o.id}>#{o.id} – {o.category} (₹{Number(o.total_amount).toFixed(0)})</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea className="form-control" rows={4} value={form.description} onChange={set('description')}
              placeholder="Describe your issue in detail…" />
            {errors.description && <div className="form-error">{errors.description}</div>}
          </div>
          <button className="btn btn-primary" disabled={loading}>
            {loading ? 'Creating…' : 'Create Ticket & Chat'}
          </button>
        </form>
      </div>
    </div>
  );
}
