import { formatDateTime, formatNumber } from '../utils.js';

export default function PhotoGallery({ photos }) {
  const list = Array.isArray(photos) ? photos : [];

  return (
    <article className="card">
      <header className="card-head">
        <h2>Photos du jour</h2>
        <span className="muted">Une image stockée en base par jour</span>
      </header>
      {list.length === 0 ? (
        <p className="muted">Pas encore de photo quotidienne.</p>
      ) : (
        <div className="photo-grid">
          {list.map((p) => (
            <figure key={p.id} className="photo-tile">
              <img src={p.url} alt={`Plante le ${p.jour}`} />
              <figcaption>
                {p.jour}
                {p.datee ? ` · ${formatDateTime(p.datee)}` : ''}
                {p.temperature != null && (
                  <>
                    {' '}
                    · {formatNumber(p.temperature)} °C
                  </>
                )}
                {p.humidity != null && <> · {formatNumber(p.humidity)} %</>}
              </figcaption>
            </figure>
          ))}
        </div>
      )}
    </article>
  );
}
