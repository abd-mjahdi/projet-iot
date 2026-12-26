import { getPlants } from '../api.js';
import { usePoll } from '../hooks.js';
import { asArray } from '../utils.js';
import ErrorState, { Skeleton } from '../components/ErrorState.jsx';
import { LeafMark } from '../components/LeafIcon.jsx';
import PlantCard from '../components/PlantCard.jsx';

export default function Home() {
  const { data, error, loading, reload } = usePoll(getPlants, 30000, 'plants');
  const plants = asArray(data);

  return (
    <>
      <header className="site-header">
        <div className="site-header__inner">
          <LeafMark size={36} />
          <div>
            <p className="eyebrow eyebrow--on-dark">Serre intérieure</p>
            <h1>Suivi de croissance</h1>
          </div>
        </div>
      </header>

      <main className="page">
        <section className="hero">
          <p className="lede">
            Tableau de bord d’une plante d’intérieur&nbsp;: température et humidité
            mesurées en direct, confort de la zone 18–26&nbsp;°C / 40–60&nbsp;%, et
            prévision à 6 heures.
          </p>
        </section>

        {loading && !data && (
          <div className="home-grid" aria-busy="true" aria-label="Chargement des plantes">
            <Skeleton className="skeleton--card" />
          </div>
        )}

        {error && !data && (
          <ErrorState onRetry={() => reload().catch(() => {})} />
        )}

        {!error && !loading && plants.length === 0 && (
          <div className="card empty-state">
            <p>Aucune plante enregistrée pour le moment.</p>
          </div>
        )}

        {plants.length > 0 && (
          <div className="home-grid">
            {plants.slice(0, 1).map((plant) => (
              <PlantCard key={plant.id ?? plant.nom} plant={plant} />
            ))}
          </div>
        )}
      </main>
    </>
  );
}
