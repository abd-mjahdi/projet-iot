import { useState } from 'react';
import { streamUrl } from '../api.js';

export default function LiveCamera() {
  const [tick, setTick] = useState(0);
  const src = `${streamUrl()}?t=${tick}`;

  return (
    <article className="card camera-card">
      <header className="card-head">
        <h2>Caméra live</h2>
        <span className="muted">ustreamer</span>
      </header>
      <div className="camera-frame">
        <img src={src} alt="Flux caméra plante" />
      </div>
      <button
        type="button"
        className="btn btn-ghost"
        style={{ marginTop: '0.6rem' }}
        onClick={() => setTick((n) => n + 1)}
      >
        Recharger le flux
      </button>
    </article>
  );
}
