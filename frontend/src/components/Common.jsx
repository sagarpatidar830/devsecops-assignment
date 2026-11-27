export function Loading() {
  return <div className="loading">Loading…</div>;
}

export function EmptyState({ icon = '📭', message = 'Nothing here yet.' }) {
  return (
    <div className="empty-state">
      <div className="icon">{icon}</div>
      <p>{message}</p>
    </div>
  );
}

export function ErrorBanner({ error }) {
  if (!error) return null;
  return <div className="error-banner">⚠ {error}</div>;
}
