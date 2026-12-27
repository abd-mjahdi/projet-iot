import { useEffect, useRef } from 'react';

export default function LiveCamera({ plantId = 1 }) {
  const imgRef = useRef(null);

  useEffect(() => {
    const ac = new AbortController();
    let objectUrl = null;
    let stopped = false;

    const waitFrame = () =>
      new Promise((resolve) => {
        const img = imgRef.current;
        if (!img) {
          resolve();
          return;
        }
        const done = () => {
          img.removeEventListener('load', done);
          img.removeEventListener('error', done);
          resolve();
        };
        img.addEventListener('load', done);
        img.addEventListener('error', done);
      });

    async function loop() {
      while (!stopped) {
        try {
          const res = await fetch(`/api/camera/${plantId}/snapshot?t=${Date.now()}`, {
            signal: ac.signal,
            cache: 'no-store',
          });
          if (!res.ok) {
            await new Promise((r) => setTimeout(r, 250));
            continue;
          }
          const blob = await res.blob();
          if (stopped) break;
          const next = URL.createObjectURL(blob);
          if (imgRef.current) imgRef.current.src = next;
          if (objectUrl) URL.revokeObjectURL(objectUrl);
          objectUrl = next;
          await waitFrame();
        } catch (err) {
          if (stopped || ac.signal.aborted) break;
          await new Promise((r) => setTimeout(r, 250));
        }
      }
    }

    loop();
    return () => {
      stopped = true;
      ac.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [plantId]);

  return (
    <article className="card camera-card">
      <header className="card-head">
        <h2>Caméra live</h2>
        <span className="muted">ustreamer</span>
      </header>
      <div className="camera-frame">
        <img ref={imgRef} alt="Caméra plante" />
      </div>
    </article>
  );
}
