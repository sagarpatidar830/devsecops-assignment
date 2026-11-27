import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, EmptyState, ErrorBanner } from '../components/Common.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

function fmtDate(d) { return d ? new Date(d + (d.endsWith('Z') ? '' : 'Z')).toLocaleDateString() : '—'; }
function fmtAmt(a) { return `₹${Number(a).toFixed(2)}`; }

export default function Dashboard() {
  const [orders, setOrders] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [refunds, setRefunds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.listOrders(), api.listTickets(), api.listRefunds()])
      .then(([o, t, r]) => { setOrders(o.slice(0,5)); setTickets(t.filter(x => x.status !== 'closed').slice(0,5)); setRefunds(r); })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loading />;

  return (
    <div>
      <h1 className="page-title">My Dashboard</h1>
      <ErrorBanner error={error} />

      <div className="grid-2">
        <div>
          <div className="card">
            <div className="flex" style={{ justifyContent: 'space-between', alignItems: 'center', marginBottom: '.75rem' }}>
              <h2 className="card-title">Recent Orders</h2>
              <Link className="btn btn-secondary btn-sm" to="/tickets/new">+ New Ticket</Link>
            </div>
            {orders.length === 0 ? <EmptyState icon="📦" message="No orders yet." /> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>ID</th><th>Category</th><th>Amount</th><th>Status</th><th></th></tr></thead>
                  <tbody>
                    {orders.map(o => (
                      <tr key={o.id}>
                        <td data-label="ID">#{o.id}</td>
                        <td data-label="Category">{o.category}</td>
                        <td data-label="Amount">{fmtAmt(o.total_amount)}</td>
                        <td data-label="Status"><StatusBadge status={o.status} /></td>
                        <td><Link className="link" to={`/orders/${o.id}`}>View</Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="card">
            <h2 className="card-title">Refund Status</h2>
            {refunds.length === 0 ? <EmptyState icon="💳" message="No refunds requested." /> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>ID</th><th>Amount</th><th>Status</th><th>Date</th></tr></thead>
                  <tbody>
                    {refunds.map(r => (
                      <tr key={r.id}>
                        <td data-label="ID">#{r.id}</td>
                        <td data-label="Amount">{fmtAmt(r.amount)}</td>
                        <td data-label="Status"><StatusBadge status={r.status} /></td>
                        <td data-label="Date">{fmtDate(r.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <h2 className="card-title">Open Tickets</h2>
          {tickets.length === 0 ? <EmptyState icon="🎫" message="No open tickets." /> : (
            tickets.map(t => (
              <div key={t.id} style={{ padding: '.6rem 0', borderBottom: '1px solid #f3f4f6' }}>
                <div className="flex" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <Link className="link" to={`/tickets/${t.id}/chat`}>{t.subject}</Link>
                    <div className="text-sm text-muted">{t.category} · {fmtDate(t.created_at)}</div>
                  </div>
                  <StatusBadge status={t.status} />
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
