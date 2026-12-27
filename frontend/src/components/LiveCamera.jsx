export default function LiveCamera() {
  return (
    <article className="card camera-card">
      <header className="card-head">
        <h2>Caméra live</h2>
        <span className="muted">ustreamer</span>
      </header>
      <div className="camera-frame">
        <img src="/stream" alt="Caméra plante" />
      </div>
    </article>
  );
}
