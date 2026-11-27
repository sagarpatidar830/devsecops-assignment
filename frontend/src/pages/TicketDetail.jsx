import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, ErrorBanner } from '../components/Common.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import ChatBubble from '../components/ChatBubble.jsx';

const STATUSES = ['open', 'pending_customer', 'escalated', 'resolved', 'closed'];

export default function TicketDetail() {
  const { id } = useParams();
  const [ticket, setTicket] = useState(null);
  const [messages, setMessages] = useState([]);
  const [order, setOrder] = useState(null);
  const [escalations, setEscalations] = useState([]);
  const [note, setNote] = useState('');
  const [newStatus, setNewStatus] = useState('');
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.getTicket(id), api.listMessages(id), api.listEscalations()])
      .then(([t, m, escs]) => {
        setTicket(t);
        setMessages(m);
        setNewStatus(t.status);
        setEscalations(escs.filter(e => e.ticket_id === t.id));
        if (t.order_id) return api.getOrder ? null : null;
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  async function addNote(e) {
    e.preventDefault();
    if (!note.trim()) return;
    setUpdating(true);
    try {
      const msg = await api.addMessage(id, note);
      setMessages(prev => [...prev, msg]);
      setNote('');
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdating(false);
    }
  }

  async function updateStatus(e) {
    e.preventDefault();
    setUpdating(true);
    try {
      const t = await api.updateTicketStatus(id, newStatus);
      setTicket(t);
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdating(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <div>
      <div className="flex gap-2" style={{ alignItems: 'center', marginBottom: '1rem' }}>
        <Link className="link" to="/staff">← Back</Link>
        <h1 className="page-title" style={{ margin: 0 }}>Ticket #{id}: {ticket?.subject}</h1>
        {ticket && <StatusBadge status={ticket.status} />}
      </div>
      <ErrorBanner error={error} />

      <div className="grid-2">
        <div>
          <div className="card">
            <h2 className="card-title">Conversation</h2>
            <div style={{ maxHeight: 400, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '.5rem', padding: '.5rem 0' }}>
              {messages.map(m => <ChatBubble key={m.id} message={m} />)}
            </div>
            <form onSubmit={addNote} className="flex gap-1 mt-2">
              <input className="form-control" placeholder="Add internal note…" value={note} onChange={e => setNote(e.target.value)} />
              <button className="btn btn-secondary" disabled={updating || !note.trim()}>Add Note</button>
            </form>
          </div>
        </div>

        <div>
          <div className="card">
            <h2 className="card-title">Ticket Info</h2>
            <table>
              <tbody>
                <tr><td><strong>Category</strong></td><td>{ticket?.category}</td></tr>
                <tr><td><strong>Priority</strong></td><td><StatusBadge status={ticket?.priority} /></td></tr>
                <tr><td><strong>Status</strong></td><td><StatusBadge status={ticket?.status} /></td></tr>
                {ticket?.order_id && <tr><td><strong>Order</strong></td><td>#{ticket.order_id}</td></tr>}
              </tbody>
            </table>
            <form onSubmit={updateStatus} className="flex gap-1 mt-2">
              <select className="form-control" value={newStatus} onChange={e => setNewStatus(e.target.value)}>
                {STATUSES.map(s => <option key={s}>{s}</option>)}
              </select>
              <button className="btn btn-primary btn-sm" disabled={updating}>Update</button>
            </form>
          </div>

          {escalations.length > 0 && (
            <div className="card">
              <h2 className="card-title">Escalations</h2>
              {escalations.map(esc => (
                <div key={esc.id} style={{ padding: '.5rem 0', borderBottom: '1px solid #f3f4f6' }}>
                  <div className="flex" style={{ justifyContent: 'space-between' }}>
                    <span className="text-sm">{esc.summary.slice(0, 60)}</span>
                    <StatusBadge status={esc.decision} />
                  </div>
                  <Link className="link text-sm" to={`/staff/escalations/${esc.id}`}>Review →</Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
