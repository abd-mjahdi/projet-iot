import { useEffect, useState } from 'react';

export default function LiveCamera({ plantId = 1 }) {
  const [tick, setTick] = useState(() => Date.now());

  useEffect(() => {
    const id = window.setInterval(() => setTick(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <article className="card camera-card">
      <header className="card-head">
        <h2>Caméra live</h2>
        <span className="muted">ustreamer</span>
      </header>
      <div className="camera-frame">
        <img
          src={`/api/camera/${plantId}/snapshot?t=${tick}`}
          alt="Caméra plante"
        />
      </div>
    </article>
  );
}
