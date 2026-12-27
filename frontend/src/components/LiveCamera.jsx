import { useEffect, useRef } from 'react';

const SOI = [0xff, 0xd8];
const EOI = [0xff, 0xd9];

function findPair(buf, start, a, b) {
  for (let i = start; i < buf.length - 1; i += 1) {
    if (buf[i] === a && buf[i + 1] === b) return i;
  }
  return -1;
}

function concat(a, b) {
  const out = new Uint8Array(a.length + b.length);
  out.set(a, 0);
  out.set(b, a.length);
  return out;
}

export default function LiveCamera() {
  const imgRef = useRef(null);

  useEffect(() => {
    const ac = new AbortController();
    let objectUrl = null;
    let cancelled = false;

    async function play() {
      const res = await fetch('/stream', { signal: ac.signal, cache: 'no-store' });
      if (!res.ok || !res.body) return;
      const reader = res.body.getReader();
      let buf = new Uint8Array(0);
      let scan = 0;

      while (!cancelled) {
        const { done, value } = await reader.read();
        if (done) break;
        buf = concat(buf, value);

        while (true) {
          const soi = findPair(buf, scan, SOI[0], SOI[1]);
          if (soi < 0) {
            scan = Math.max(0, buf.length - 1);
            break;
          }
          if (soi > 0) {
            buf = buf.subarray(soi);
            scan = 0;
          }
          const eoi = findPair(buf, 2, EOI[0], EOI[1]);
          if (eoi < 0) {
            scan = Math.max(0, buf.length - 1);
            break;
          }
          const frame = buf.slice(0, eoi + 2);
          buf = buf.subarray(eoi + 2);
          scan = 0;
          const url = URL.createObjectURL(new Blob([frame], { type: 'image/jpeg' }));
          if (imgRef.current) imgRef.current.src = url;
          if (objectUrl) URL.revokeObjectURL(objectUrl);
          objectUrl = url;
        }

        if (buf.length > 3_000_000) {
          buf = buf.subarray(-512_000);
          scan = 0;
        }
      }
    }

    play().catch(() => {});
    return () => {
      cancelled = true;
      ac.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, []);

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
