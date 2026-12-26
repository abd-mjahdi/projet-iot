import { formatInt } from '../utils.js';

export default function ComfortScore({ value }) {
  const raw = value == null || Number.isNaN(Number(value)) ? null : Number(value);
  const v = raw == null ? 0 : Math.max(0, Math.min(100, Math.round(raw)));
  const r = 54;
  const circ = 2 * Math.PI * r;
  const offset = circ - (v / 100) * circ;
  const tone = raw == null ? 'neutral' : v >= 80 ? 'good' : v >= 50 ? 'warn' : 'bad';
  const color = {
    good: '#2D6A4F',
    warn: '#BC6C25',
    bad: '#9B2226',
    neutral: '#95D5B2',
  }[tone];

  return (
    <article className="card comfort-card" aria-label={`Indice de confort ${raw == null ? 'indisponible' : `${v} sur 100`}`}>
      <p className="metric-card__label">Indice de confort</p>
      <div className="comfort-ring">
        <svg viewBox="0 0 140 140" width="140" height="140" aria-hidden="true">
          <circle cx="70" cy="70" r={r} stroke="#E9E1D0" strokeWidth="12" fill="none" />
          <circle
            cx="70"
            cy="70"
            r={r}
            stroke={color}
            strokeWidth="12"
            fill="none"
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            transform="rotate(-90 70 70)"
          />
        </svg>
        <div className="comfort-ring__value">
          <strong>{raw == null ? '—' : formatInt(v)}</strong>
          <span>/ 100</span>
        </div>
      </div>
      <p className="metric-card__hint">
        Distance aux plages 18–26 °C et 40–60&nbsp;%
      </p>
    </article>
  );
}
