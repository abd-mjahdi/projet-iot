export default function StatusPill({ ok, loading = false }) {
  let label = 'Inconnu';
  let kind = 'unknown';

  if (loading && ok == null) {
    label = '…';
    kind = 'unknown';
  } else if (ok === true) {
    label = 'OK';
    kind = 'ok';
  } else if (ok === false) {
    label = 'Alerte';
    kind = 'alert';
  }

  return (
    <span className={`status-pill status-pill--${kind}`} role="status">
      <span className="status-pill__dot" aria-hidden="true" />
      {label}
    </span>
  );
}
