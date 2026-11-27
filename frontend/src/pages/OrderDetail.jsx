import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, ErrorBanner } from '../components/Common.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import RefundStepper from '../components/RefundStepper.jsx';

function fmtDate(d) { return d ? new Date(d + (d.endsWith('Z') ? '' : 'Z')).toLocaleDateString() : '—'; }

export default function OrderDetail() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [refunds, setRefunds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.getOrder(id), api.listRefunds()])
      .then(([o, r]) => {
        setOrder(o);
        setRefunds(r.filter(x => x.order_id === o.id));
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <Loading />;
  if (error) return <ErrorBanner error={error} />;
  if (!order) return null;

  const items = Array.isArray(order.items) ? order.items : [];

  return (
    <div>
      <h1 className="page-title">Order #{order.id}</h1>
      <div className="grid-2">
        <div className="card">
          <h2 className="card-title">Order Details</h2>
          <table>
            <tbody>
              <tr><td><strong>Category</strong></td><td>{order.category}</td></tr>
              <tr><td><strong>Status</strong></td><td><StatusBadge status={order.status} /></td></tr>
              <tr><td><strong>Total</strong></td><td>₹{Number(order.total_amount).toFixed(2)}</td></tr>
              <tr><td><strong>Delivery</strong></td><td>{fmtDate(order.delivery_date)}</td></tr>
              <tr><td><strong>Ordered</strong></td><td>{fmtDate(order.created_at)}</td></tr>
            </tbody>
          </table>
          {items.length > 0 && (
            <div className="mt-2">
              <strong>Items:</strong>
              <ul style={{ paddingLeft: '1.2rem', marginTop: '.3rem' }}>
                {items.map((item, i) => (
                  <li key={i} className="text-sm">{item.name} × {item.qty}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="card">
          <h2 className="card-title">Refunds</h2>
          {refunds.length === 0
            ? <p className="text-muted text-sm">No refunds for this order. Use the AI chat in a support ticket to request one.</p>
            : refunds.map(r => <RefundStepper key={r.id} refund={r} />)
          }
        </div>
      </div>
    </div>
  );
}
