import { formatDateTime, formatNumber } from '../utils.js';

export default function VisionCard({ vision, loading }) {
  const status = vision?.status;
  const healthy = vision?.healthy ?? (status === 'HEALTHY');
  const tone = status == null ? 'neutral' : healthy ? 'good' : 'bad';
  const label =
    status == null ? '—' : healthy ? 'Saine' : 'À surveiller';

  return (
    <article className={`card metric-card metric-card--${tone}`}>
      <p className="metric-card__label">État visuel (IA)</p>
      <p className="metric-card__value">
        <span>{loading && !vision ? '…' : label}</span>
      </p>
      {vision?.confidence != null && (
        <p className="metric-card__hint">
          Confiance {formatNumber(vision.confidence, 0)} %
        </p>
      )}
      {vision?.datee && (
        <p className="metric-card__time">MAJ {formatDateTime(vision.datee)}</p>
      )}
      {!vision?.status && !loading && (
        <p className="metric-card__hint">En attente du modèle (toutes les 15 min)</p>
      )}
    </article>
  );
}
