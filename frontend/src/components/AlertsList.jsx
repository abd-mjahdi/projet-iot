import { asArray, formatDateTime, normalizeAlert } from '../utils.js';

function typeLabel(type) {
  const t = String(type ?? '').toLowerCase();
  if (t.includes('temp')) return 'Température';
  if (t.includes('hum')) return 'Humidité';
  return type || 'Alerte';
}

export default function AlertsList({ alerts }) {
  const items = asArray(alerts).map(normalizeAlert);

  return (
    <section className="card alerts-card">
      <header className="card-head">
        <h2>Alertes</h2>
        <span className="muted">{items.length} récente{items.length > 1 ? 's' : ''}</span>
      </header>

      {items.length === 0 ? (
        <p className="empty-state empty-state--compact">Aucune alerte</p>
      ) : (
        <ul className="alerts-list">
          {items.map((a) => (
            <li key={a.id ?? `${a.datee}-${a.message}`} className="alert-item">
              <time dateTime={a.datee}>{formatDateTime(a.datee)}</time>
              <span className={`alert-type alert-type--${String(a.type).toLowerCase()}`}>
                {typeLabel(a.type)}
              </span>
              <p>
                {a.message}
                {a.valeur != null && (
                  <>
                    {' '}
                    <span className="muted">({a.valeur})</span>
                  </>
                )}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
