export default function ErrorState({
  title = 'Connexion impossible',
  message = 'Impossible de joindre le serveur. Vérifiez que le backend FastAPI tourne sur le port 8000, puis réessayez.',
  onRetry,
}) {
  return (
    <div className="error-panel" role="alert">
      <div className="error-panel__icon" aria-hidden="true">
        <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
          <circle cx="18" cy="18" r="16" stroke="#9B2226" strokeWidth="2" />
          <path d="M18 10v10" stroke="#9B2226" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx="18" cy="25" r="1.6" fill="#9B2226" />
        </svg>
      </div>
      <h2 className="error-panel__title">{title}</h2>
      <p className="error-panel__text">{message}</p>
      {onRetry && (
        <button type="button" className="btn btn-retry" onClick={onRetry}>
          Réessayer
        </button>
      )}
    </div>
  );
}

export function InlineError({ message, onRetry }) {
  return (
    <div className="inline-error" role="status">
      <p>{message}</p>
      {onRetry && (
        <button type="button" className="btn btn-ghost" onClick={onRetry}>
          Réessayer
        </button>
      )}
    </div>
  );
}

export function Skeleton({ className = '' }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />;
}
