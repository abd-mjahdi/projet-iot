import { useState } from 'react';
import { predictVisionNow } from '../api.js';
import { formatDateTime, formatNumber } from '../utils.js';

export default function VisionCard({ vision, loading, plantId, onPredicted }) {
  const [predicting, setPredicting] = useState(false);
  const [error, setError] = useState('');
  const status = vision?.status;
  const healthy = vision?.healthy ?? (status === 'HEALTHY');
  const tone = status == null ? 'neutral' : healthy ? 'good' : 'bad';
  const label = status == null ? '—' : healthy ? 'Saine' : 'À surveiller';

  async function predictNow() {
    setPredicting(true);
    setError('');
    try {
      await predictVisionNow(plantId);
      await onPredicted?.();
    } catch {
      setError("L’analyse a échoué. Vérifiez la caméra et le modèle.");
    } finally {
      setPredicting(false);
    }
  }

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
      <button
        className="vision-run-button"
        type="button"
        onClick={predictNow}
        disabled={predicting}
      >
        {predicting ? 'Analyse en cours…' : 'Prédire maintenant'}
      </button>
      {error && <p className="vision-run-error" role="alert">{error}</p>}
    </article>
  );
}
