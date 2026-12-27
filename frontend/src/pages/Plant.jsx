import { useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  getAlerts,
  getCurrent,
  getMesures,
  getPhotos,
  getPlant,
  getPredictions,
  getStats,
  getVision,
} from '../api.js';
import AlertsList from '../components/AlertsList.jsx';
import Charts from '../components/Charts.jsx';
import ComfortScore from '../components/ComfortScore.jsx';
import ErrorState, { InlineError } from '../components/ErrorState.jsx';
import { LeafMark } from '../components/LeafIcon.jsx';
import LiveCamera from '../components/LiveCamera.jsx';
import MetricCard from '../components/MetricCard.jsx';
import PhotoGallery from '../components/PhotoGallery.jsx';
import PredictionsCard from '../components/PredictionsCard.jsx';
import StatsRow from '../components/StatsRow.jsx';
import StatusPill from '../components/StatusPill.jsx';
import VisionCard from '../components/VisionCard.jsx';
import { usePoll } from '../hooks.js';
import {
  asArray,
  currentFields,
  HUM_MAX,
  HUM_MIN,
  plantFields,
  pick,
  TEMP_MAX,
  TEMP_MIN,
} from '../utils.js';

export default function Plant() {
  const { id } = useParams();

  const fetchPlant = useCallback(() => getPlant(id), [id]);
  const fetchCurrent = useCallback(() => getCurrent(id), [id]);
  const fetchMesures = useCallback(() => getMesures(id, 24), [id]);
  const fetchPred = useCallback(() => getPredictions(id), [id]);
  const fetchStats = useCallback(() => getStats(id), [id]);
  const fetchAlerts = useCallback(() => getAlerts(id, 50), [id]);
  const fetchVision = useCallback(() => getVision(id), [id]);
  const fetchPhotos = useCallback(() => getPhotos(id), [id]);

  const plantQ = usePoll(fetchPlant, 30000, `plant-${id}`);
  const currentQ = usePoll(fetchCurrent, 5000, `current-${id}`);
  const mesuresQ = usePoll(fetchMesures, 30000, `mesures-${id}`);
  const predQ = usePoll(fetchPred, 30000, `pred-${id}`);
  const statsQ = usePoll(fetchStats, 30000, `stats-${id}`);
  const alertsQ = usePoll(fetchAlerts, 15000, `alerts-${id}`);
  const visionQ = usePoll(fetchVision, 15000, `vision-${id}`);
  const photosQ = usePoll(fetchPhotos, 60000, `photos-${id}`);

  const plant = plantFields(plantQ.data);
  const current = currentFields(currentQ.data) ?? currentFields(plant?.current);
  const inRange = current?.inRange ?? plant?.inRange;
  const comfort =
    pick(currentQ.data, 'comfort_score', 'comfortScore') ??
    pick(plantQ.data, 'comfort_score', 'comfortScore') ??
    plant?.comfortScore;

  const hardFail = plantQ.error && !plantQ.data && currentQ.error && !currentQ.data;

  return (
    <>
      <header className="site-header site-header--compact">
        <div className="site-header__inner">
          <LeafMark size={32} />
          <div className="site-header__titles">
            <Link to="/" className="back-link">
              ← Plantes
            </Link>
            <div className="site-header__row">
              <h1>{plant?.nom ?? (plantQ.loading ? 'Chargement…' : `Plante ${id}`)}</h1>
              <StatusPill ok={inRange} loading={currentQ.loading && !current} />
            </div>
            {plant && (
              <p className="header-meta">
                {[plant.espece, plant.lieu].filter(Boolean).join(' · ')}
              </p>
            )}
          </div>
        </div>
      </header>

      <main className="page page--detail">
        {hardFail && (
          <ErrorState
            title="Tableau de bord inaccessible"
            onRetry={() => {
              plantQ.reload().catch(() => {});
              currentQ.reload().catch(() => {});
            }}
          />
        )}

        {!hardFail && (
          <>
            <section className="live-grid" aria-label="Mesures en direct">
              <LiveCamera plantId={id} />
              <MetricCard
                label="Température actuelle"
                value={current?.temperature}
                unit="°C"
                ok={current?.inRangeTemp}
                hint={`Zone OK : ${TEMP_MIN}–${TEMP_MAX} °C`}
                updatedAt={current?.datee}
              />
              <MetricCard
                label="Humidité actuelle"
                value={current?.humidity}
                unit="%"
                ok={current?.inRangeHum}
                hint={`Zone OK : ${HUM_MIN}–${HUM_MAX} %`}
                updatedAt={current?.datee}
              />
              <ComfortScore value={comfort} />
              <VisionCard
                vision={visionQ.data ?? plantQ.data?.vision}
                loading={visionQ.loading}
                plantId={id}
                onPredicted={() => Promise.all([visionQ.reload(), plantQ.reload()])}
              />
            </section>

            {(currentQ.error && !current) && (
              <InlineError
                message="Mesures live indisponibles. Le capteur ou l’API ne répond pas."
                onRetry={() => currentQ.reload().catch(() => {})}
              />
            )}

            <PredictionsCard
              payload={predQ.data}
              loading={predQ.loading}
              error={predQ.error}
              onRetry={() => predQ.reload().catch(() => {})}
            />

            <StatsRow stats={statsQ.data} />

            <Charts mesures={asArray(mesuresQ.data?.mesures ?? mesuresQ.data)} />

            {mesuresQ.error && !mesuresQ.data && (
              <InlineError
                message="Historique des mesures indisponible."
                onRetry={() => mesuresQ.reload().catch(() => {})}
              />
            )}

            <PhotoGallery photos={photosQ.data} />

            <AlertsList alerts={alertsQ.data?.alerts ?? alertsQ.data} />
          </>
        )}
      </main>
    </>
  );
}
