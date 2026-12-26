import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { formatNumber, normalizePredictionPoint, pick } from '../utils.js';

const TOOLTIP_STYLE = {
  background: '#FFFbf3',
  border: '1px solid #D8E2DC',
  borderRadius: 12,
  fontSize: 13,
};

export default function PredictionsCard({ payload, loading, error, onRetry }) {
  const rawPoints = Array.isArray(payload)
    ? payload
    : (payload?.points ?? payload?.forecast ?? []);
  const points = rawPoints
    .map(normalizePredictionPoint)
    .sort((a, b) => a.horizonHours - b.horizonHours)
    .map((p) => ({
      ...p,
      label: `+${p.horizonHours} h`,
    }));

  const trainedOn = pick(payload, 'trained_on', 'trainedOn');
  const generatedAt = pick(payload, 'generated_at', 'generatedAt');

  return (
    <article className="card predictions-card">
      <header className="card-head">
        <div>
          <h2>Prévision 6 heures</h2>
          {generatedAt && (
            <p className="muted">Calculée {new Date(generatedAt).toLocaleString('fr-FR')}</p>
          )}
        </div>
      </header>

      {loading && !payload && !error && (
        <p className="muted">Chargement des prévisions…</p>
      )}

      {error && !points.length && (
        <div className="empty-state">
          <p>Prévisions indisponibles pour le moment.</p>
          {onRetry && (
            <button type="button" className="btn btn-ghost" onClick={onRetry}>
              Réessayer
            </button>
          )}
        </div>
      )}

      {!error && !loading && points.length === 0 && (
        <div className="empty-state">
          <p>Modèle non entraîné ou données insuffisantes.</p>
        </div>
      )}

      {points.length > 0 && (
        <>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={260}>
              <ComposedChart data={points} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="predTempFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2D6A4F" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#2D6A4F" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="predHumFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#52B788" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#52B788" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#D8E2DC" />
                <XAxis dataKey="label" tick={{ fill: '#52796F', fontSize: 12 }} />
                <YAxis
                  yAxisId="t"
                  tick={{ fill: '#2D6A4F', fontSize: 12 }}
                  unit="°"
                  width={42}
                />
                <YAxis
                  yAxisId="h"
                  orientation="right"
                  tick={{ fill: '#40916C', fontSize: 12 }}
                  unit="%"
                  width={42}
                />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend />
                <Area
                  yAxisId="t"
                  type="monotone"
                  dataKey="temperature"
                  name="Température"
                  stroke="#2D6A4F"
                  fill="url(#predTempFill)"
                  strokeWidth={2}
                />
                <Area
                  yAxisId="h"
                  type="monotone"
                  dataKey="humidity"
                  name="Humidité"
                  stroke="#52B788"
                  fill="url(#predHumFill)"
                  strokeWidth={2}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <div className="table-wrap">
            <table className="pred-table">
              <caption className="sr-only">Prévisions heure par heure</caption>
              <thead>
                <tr>
                  <th scope="col">Horizon</th>
                  <th scope="col">Température</th>
                  <th scope="col">Humidité</th>
                </tr>
              </thead>
              <tbody>
                {points.map((p) => (
                  <tr key={p.horizonHours}>
                    <td>+{p.horizonHours}&nbsp;h</td>
                    <td>{formatNumber(p.temperature)} °C</td>
                    <td>{formatNumber(p.humidity)}&nbsp;%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <p className="caption">
        {trainedOn
          ? `Modèle entraîné sur ${trainedOn}. Les mesures live viennent du DHT11.`
          : 'Modèle entraîné sur le jeu public UCI Occupancy Detection. Les mesures live viennent du DHT11.'}
      </p>
    </article>
  );
}
