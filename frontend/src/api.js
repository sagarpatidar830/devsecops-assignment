const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function getToken() {
  return localStorage.getItem('token');
}

export async function apiFetch(path, options = {}) {
  const token = getToken();
  const headers = { 'Content-Type': 'application/json', ...options.headers };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${BASE}${path}`, { ...options, headers });

  if (res.status === 401) {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/login';
    return;
  }

  const data = res.headers.get('content-type')?.includes('application/json')
    ? await res.json()
    : null;

  if (!res.ok) {
    const msg = data?.error?.message || data?.detail || `HTTP ${res.status}`;
    const err = new Error(msg);
    err.code = data?.error?.code;
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  // Auth
  login: (email, password) => apiFetch('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (name, email, password) => apiFetch('/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) }),
  me: () => apiFetch('/auth/me'),

  // Orders
  listOrders: () => apiFetch('/orders'),
  getOrder: (id) => apiFetch(`/orders/${id}`),

  // Tickets
  listTickets: (params = {}) => {
    const q = new URLSearchParams(Object.fromEntries(Object.entries(params).filter(([, v]) => v)));
    return apiFetch(`/tickets?${q}`);
  },
  getTicket: (id) => apiFetch(`/tickets/${id}`),
  createTicket: (body) => apiFetch('/tickets', { method: 'POST', body: JSON.stringify(body) }),
  updateTicketStatus: (id, status) => apiFetch(`/tickets/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) }),

  // Messages
  listMessages: (ticketId) => apiFetch(`/tickets/${ticketId}/messages`),
  addMessage: (ticketId, content) => apiFetch(`/tickets/${ticketId}/messages`, { method: 'POST', body: JSON.stringify({ content }) }),

  // Chat
  chat: (ticketId, content) => apiFetch(`/tickets/${ticketId}/chat`, { method: 'POST', body: JSON.stringify({ content }) }),

  // Refunds
  listRefunds: () => apiFetch('/refunds'),
  getRefund: (id) => apiFetch(`/refunds/${id}`),
  createRefund: (body) => apiFetch('/refunds', { method: 'POST', body: JSON.stringify(body) }),

  // Escalations
  listEscalations: () => apiFetch('/escalations'),
  getEscalation: (id) => apiFetch(`/escalations/${id}`),
  decideEscalation: (id, decision, internal_note) =>
    apiFetch(`/escalations/${id}/decision`, { method: 'POST', body: JSON.stringify({ decision, internal_note }) }),
};
