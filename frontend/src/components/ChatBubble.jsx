function fmt(ts) {
  return new Date(ts + (ts.endsWith('Z') ? '' : 'Z')).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export default function ChatBubble({ message }) {
  const cls = `chat-bubble bubble-${message.sender_type}`;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: message.sender_type === 'customer' ? 'flex-end' : 'flex-start' }}>
      <div className={cls}>{message.content}</div>
      <span className="bubble-time">{fmt(message.created_at)}</span>
    </div>
  );
}
