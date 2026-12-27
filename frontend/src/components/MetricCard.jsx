import { formatDateTime, formatNumber } from '../utils.js';

export default function MetricCard({
  label,
  value,
  unit,
  ok,
  hint,
  updatedAt,
}) {
  const tone = ok === false ? 'bad' : ok === true ? 'good' : 'neutral';

  return (
    <article className={`card metric-card metric-card--${tone}`}>
      <p className="metric-card__label">{label}</p>
      <p className="metric-card__value">
        <span>{value == null ? 'En attente' : formatNumber(value)}</span>
        {unit && <span className="metric-card__unit">{unit}</span>}
      </p>
      {hint && <p className="metric-card__hint">{hint}</p>}
      {updatedAt && (
        <p className="metric-card__time">MAJ {formatDateTime(updatedAt)}</p>
      )}
    </article>
  );
}
