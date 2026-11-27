import { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api.js';
import { Loading, ErrorBanner } from '../components/Common.jsx';
import ChatBubble from '../components/ChatBubble.jsx';
import StatusBadge from '../components/StatusBadge.jsx';

export default function TicketChat() {
  const { id } = useParams();
  const [ticket, setTicket] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [typing, setTyping] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef(null);

  useEffect(() => {
    Promise.all([api.getTicket(id), api.listMessages(id)])
      .then(([t, m]) => { setTicket(t); setMessages(m); })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, typing]);

  async function handleSend(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    setSending(true);
    setTyping(true);
    setError('');
    try {
      const res = await api.chat(id, text);
      setMessages(prev => [...prev, ...res.messages]);
      // Refresh ticket status
      api.getTicket(id).then(setTicket).catch(() => {});
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
      setTyping(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <div>
      <div className="flex gap-2" style={{ alignItems: 'center', marginBottom: '1rem' }}>
        <h1 className="page-title" style={{ margin: 0 }}>{ticket?.subject}</h1>
        {ticket && <StatusBadge status={ticket.status} />}
      </div>
      <ErrorBanner error={error} />
      <div className="card" style={{ padding: 0 }}>
        <div className="chat-container">
          <div className="chat-messages">
            {messages.length === 0 && (
              <p className="text-muted text-sm" style={{ textAlign: 'center', marginTop: '2rem' }}>
                Start the conversation below. The AI agent will assist you.
              </p>
            )}
            {messages.map(m => <ChatBubble key={m.id} message={m} />)}
            {typing && <div className="typing-indicator">Agent is typing…</div>}
            <div ref={bottomRef} />
          </div>
          <form className="chat-input-row" onSubmit={handleSend}>
            <input
              className="form-control"
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Type a message…"
              disabled={sending || ticket?.status === 'closed'}
            />
            <button className="btn btn-primary" disabled={sending || !input.trim() || ticket?.status === 'closed'}>
              Send
            </button>
          </form>
        </div>
      </div>
      {ticket?.status === 'closed' && (
        <p className="text-muted text-sm mt-1" style={{ textAlign: 'center' }}>This ticket is closed.</p>
      )}
    </div>
  );
}
