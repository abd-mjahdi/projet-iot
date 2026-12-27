const API = '/api';

async function fetchJson(path) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export function getHealth() {
  return fetchJson('/health');
}

export function getPlants() {
  return fetchJson('/plants');
}

export function getPlant(id) {
  return fetchJson(`/plants/${id}`);
}

export function getCurrent(id) {
  return fetchJson(`/plants/${id}/current`);
}

export function getMesures(id, hours = 24) {
  return fetchJson(`/plants/${id}/mesures?hours=${hours}`);
}

export function getPredictions(id) {
  return fetchJson(`/plants/${id}/predictions`);
}

export function getStats(id) {
  return fetchJson(`/plants/${id}/stats`);
}

export function getAlerts(id, limit = 50) {
  return fetchJson(`/plants/${id}/alerts?limit=${limit}`);
}

export function getVision(id) {
  return fetchJson(`/plants/${id}/vision`);
}

export function predictVisionNow(id) {
  return fetchJson(`/plants/${id}/vision/predict`, { method: 'POST' });
}

export function getPhotos(id) {
  return fetchJson(`/plants/${id}/photos`);
}

export function streamUrl() {
  return '/stream';
}
