import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, ErrorBanner } from '../components/Common.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

export default function EscalationReview() {
  const { id } = useParams();
  const [esc, setEsc] = useState(null);
  const [form, setForm] = useState({ decision: 'approved', internal_note: '' });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);

  useEffect(() => {
    api.getEscalation(id)
      .then(e => { setEsc(e); if (e.decision !== 'pending') setDone(true); })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  function validate() {
    const e = {};
    if (!form.internal_note.trim()) e.internal_note = 'A note is required for all decisions.';
    return e;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }
    setErrors({});
    setSubmitting(true);
    try {
      const updated = await api.decideEscalation(id, form.decision, form.internal_note);
      setEsc(updated);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loading />;
  if (!esc) return <ErrorBanner error={error || 'Not found'} />;

  return (
    <div>
      <Link className="link" to="/staff">← Back to tickets</Link>
      <h1 className="page-title mt-2">Escalation Review #{esc.id}</h1>
      <ErrorBanner error={error} />
      <div className="grid-2">
        <div className="card">
          <h2 className="card-title">Escalation Details</h2>
          <table>
            <tbody>
              <tr><td><strong>Ticket</strong></td><td><Link className="link" to={`/staff/tickets/${esc.ticket_id}`}>#{esc.ticket_id}</Link></td></tr>
              <tr><td><strong>Priority</strong></td><td><StatusBadge status={esc.priority} /></td></tr>
              <tr><td><strong>Decision</strong></td><td><StatusBadge status={esc.decision} /></td></tr>
              {esc.refund_id && <tr><td><strong>Refund</strong></td><td>#{esc.refund_id}</td></tr>}
            </tbody>
          </table>
          <div className="mt-2">
            <strong>Summary:</strong>
            <p className="text-sm mt-1">{esc.summary}</p>
          </div>
          {esc.internal_note && (
            <div className="mt-2">
              <strong>Internal Note:</strong>
              <p className="text-sm mt-1">{esc.internal_note}</p>
            </div>
          )}
        </div>

        <div className="card">
          <h2 className="card-title">Make Decision</h2>
          {done ? (
            <p className="text-muted">Decision recorded: <StatusBadge status={esc.decision} /></p>
          ) : (
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Decision</label>
                <div className="flex gap-1" style={{ flexWrap: 'wrap' }}>
                  {[['approved', 'btn-success', '✓ Approve'], ['rejected', 'btn-danger', '✗ Reject'], ['more_info', 'btn-warning', '? More Info']].map(([v, cls, label]) => (
                    <button key={v} type="button" className={`btn ${cls}${form.decision === v ? '' : ' btn-secondary'}`}
                      style={form.decision === v ? {} : { background: '#e5e7eb', color: '#374151' }}
                      onClick={() => setForm(f => ({ ...f, decision: v }))}>
                      {label}
                    </button>
                  ))}
                </div>
              </div>
              <div className="form-group">
                <label>Internal Note (required)</label>
                <textarea className="form-control" rows={4} value={form.internal_note}
                  onChange={e => setForm(f => ({ ...f, internal_note: e.target.value }))}
                  placeholder="Explain your decision…" />
                {errors.internal_note && <div className="form-error">{errors.internal_note}</div>}
              </div>
              <button className="btn btn-primary" disabled={submitting}>{submitting ? 'Submitting…' : 'Submit Decision'}</button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
