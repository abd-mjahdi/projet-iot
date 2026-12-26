import { useEffect, useState } from 'react';
import { cameraUrl } from '../api.js';
import { CameraOffIcon } from './LeafIcon.jsx';

export default function LiveCamera({ plantId }) {
  const [failed, setFailed] = useState(false);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    setFailed(false);
  }, [plantId, tick]);

  const base = cameraUrl(plantId);
  const src = tick ? `${base}?t=${tick}` : base;

  return (
    <article className="card camera-card">
      <header className="card-head">
        <h2>Caméra live</h2>
        <span className="muted">Flux MJPEG</span>
      </header>
      <div className="camera-frame">
        {failed ? (
          <div className="camera-placeholder">
            <CameraOffIcon />
            <p>Caméra indisponible</p>
            <button type="button" className="btn btn-ghost" onClick={() => setTick((n) => n + 1)}>
              Réessayer
            </button>
          </div>
        ) : (
          <img
            src={src}
            alt="Flux caméra"
            onError={() => setFailed(true)}
          />
        )}
      </div>
    </article>
  );
}
