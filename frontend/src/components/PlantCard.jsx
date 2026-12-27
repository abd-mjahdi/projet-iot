import { Link } from 'react-router-dom';
import { getCurrent } from '../api.js';
import { usePoll } from '../hooks.js';
import { currentFields, plantFields } from '../utils.js';
import { PlantIllustration } from './LeafIcon.jsx';
import StatusPill from './StatusPill.jsx';

export default function PlantCard({ plant }) {
  const p = plantFields(plant);
  const { data, loading } = usePoll(() => getCurrent(p.id), 5000, p.id);
  const current = currentFields(data) ?? currentFields(p.current);

  return (
    <Link
      to={`/plante/${p.id}`}
      className="plant-card"
      aria-label={`Ouvrir le tableau de bord de ${p.nom}`}
    >
      <div className="plant-card__art">
        <PlantIllustration />
      </div>
      <div className="plant-card__body">
        <div className="plant-card__top">
          <p className="eyebrow">Plante d’intérieur</p>
          <StatusPill ok={current?.inRange} loading={loading} />
        </div>
        <h2 className="plant-card__title">{p.nom}</h2>
        <p className="plant-card__meta">
          {[p.espece, p.lieu].filter(Boolean).join(' · ') || 'Fiche plante'}
        </p>
        <p className="plant-card__metrics">
          {current?.temperature == null
            ? 'En attente du capteur DHT11…'
            : `${Number(current.temperature).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} °C · ${Number(current.humidity).toLocaleString('fr-FR', { maximumFractionDigits: 0 })} %`}
        </p>
        <p className="plant-card__cta">
          Voir le tableau de bord
          <span aria-hidden="true"> →</span>
        </p>
      </div>
    </Link>
  );
}
