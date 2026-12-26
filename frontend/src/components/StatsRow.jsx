import { formatInt, formatNumber, pick } from '../utils.js';

function Stat({ label, children }) {
  return (
    <article className="stat-chip">
      <p className="stat-chip__label">{label}</p>
      <div className="stat-chip__value">{children}</div>
    </article>
  );
}

function Triple({ min, avg, max, unit }) {
  return (
    <p className="stat-triple">
      <span>
        <small>min</small> {formatNumber(min)}
      </span>
      <span>
        <small>moy</small> {formatNumber(avg)}
      </span>
      <span>
        <small>max</small> {formatNumber(max)} {unit}
      </span>
    </p>
  );
}

export default function StatsRow({ stats }) {
  const count = pick(stats, 'count');
  const tempMin = pick(stats, 'temp_min', 'tempMin');
  const tempAvg = pick(stats, 'temp_avg', 'tempAvg');
  const tempMax = pick(stats, 'temp_max', 'tempMax');
  const humMin = pick(stats, 'hum_min', 'humMin');
  const humAvg = pick(stats, 'hum_avg', 'humAvg');
  const humMax = pick(stats, 'hum_max', 'humMax');
  const pct = pick(stats, 'pct_time_in_range', 'pctTimeInRange');
  const alerts = pick(stats, 'alerts_24h', 'alerts24h');

  if (!stats) {
    return (
      <section className="stats-row" aria-label="Statistiques 24 heures">
        <Stat label="Mesures 24 h">—</Stat>
        <Stat label="Température">—</Stat>
        <Stat label="Humidité">—</Stat>
        <Stat label="Temps dans la zone">—</Stat>
        <Stat label="Alertes 24 h">—</Stat>
      </section>
    );
  }

  return (
    <section className="stats-row" aria-label="Statistiques 24 heures">
      <Stat label="Mesures 24 h">
        <strong>{formatInt(count)}</strong>
      </Stat>
      <Stat label="Température">
        <Triple min={tempMin} avg={tempAvg} max={tempMax} unit="°C" />
      </Stat>
      <Stat label="Humidité">
        <Triple min={humMin} avg={humAvg} max={humMax} unit="%" />
      </Stat>
      <Stat label="Temps dans la zone">
        <strong>{formatNumber(pct, 0)}&nbsp;%</strong>
      </Stat>
      <Stat label="Alertes 24 h">
        <strong>{formatInt(alerts)}</strong>
      </Stat>
    </section>
  );
}
