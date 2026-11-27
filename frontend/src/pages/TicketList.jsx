import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, EmptyState, ErrorBanner } from '../components/Common.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

const STATUSES = ['', 'open', 'pending_customer', 'escalated', 'resolved', 'closed'];
const PRIORITIES = ['', 'low', 'medium', 'high', 'urgent'];

function fmtDate(d) { return d ? new Date(d + (d.endsWith('Z') ? '' : 'Z')).toLocaleDateString() : '—'; }

export default function TicketList() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filters, setFilters] = useState({ status: '', priority: '', search: '' });

  function fetchTickets() {
    setLoading(true);
    api.listTickets(filters)
      .then(setTickets)
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => { fetchTickets(); }, []);

  function handleFilter(e) {
    e.preventDefault();
    fetchTickets();
  }

  const set = (k) => (e) => setFilters(f => ({ ...f, [k]: e.target.value }));

  return (
    <div>
      <h1 className="page-title">Ticket Queue</h1>
      <ErrorBanner error={error} />
      <form onSubmit={handleFilter} className="card">
        <div className="filters">
          <div className="form-group">
            <label>Status</label>
            <select className="form-control" value={filters.status} onChange={set('status')}>
              {STATUSES.map(s => <option key={s} value={s}>{s || 'All'}</option>)}
            </select>
          </div>
          <div className="form-group">
            <label>Priority</label>
            <select className="form-control" value={filters.priority} onChange={set('priority')}>
              {PRIORITIES.map(p => <option key={p} value={p}>{p || 'All'}</option>)}
            </select>
          </div>
          <div className="form-group" style={{ flex: 1 }}>
            <label>Search</label>
            <input className="form-control" placeholder="Subject or description…" value={filters.search} onChange={set('search')} />
          </div>
          <button type="submit" className="btn btn-primary">Filter</button>
        </div>
      </form>

      {loading ? <Loading /> : tickets.length === 0 ? <EmptyState icon="🎫" message="No tickets found." /> : (
        <div className="card table-wrap">
          <table>
            <thead>
              <tr><th>ID</th><th>Subject</th><th>Category</th><th>Status</th><th>Priority</th><th>Created</th><th></th></tr>
            </thead>
            <tbody>
              {tickets.map(t => (
                <tr key={t.id}>
                  <td data-label="ID">#{t.id}</td>
                  <td data-label="Subject">{t.subject}</td>
                  <td data-label="Category">{t.category}</td>
                  <td data-label="Status"><StatusBadge status={t.status} /></td>
                  <td data-label="Priority"><StatusBadge status={t.priority} /></td>
                  <td data-label="Created">{fmtDate(t.created_at)}</td>
                  <td><Link className="link" to={`/staff/tickets/${t.id}`}>View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
