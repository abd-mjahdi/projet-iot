export const TEMP_MIN = 18;
export const TEMP_MAX = 26;
export const HUM_MIN = 40;
export const HUM_MAX = 60;

export function pick(obj, ...keys) {
  if (!obj) return undefined;
  for (const key of keys) {
    if (obj[key] !== undefined && obj[key] !== null) return obj[key];
  }
  return undefined;
}

export function asArray(data) {
  if (!data) return [];
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.plants)) return data.plants;
  if (Array.isArray(data.items)) return data.items;
  return [data];
}

export function plantFields(p) {
  if (!p) return null;
  return {
    id: pick(p, 'id'),
    nom: pick(p, 'nom', 'name') ?? 'Plante',
    espece: pick(p, 'espece', 'species') ?? '',
    lieu: pick(p, 'lieu', 'location') ?? '',
    comfortScore: pick(p, 'comfort_score', 'comfortScore'),
    inRange: pick(p, 'in_range', 'inRange'),
    current: p.current ?? null,
  };
}

export function currentFields(c) {
  if (!c) return null;
  const temperature = pick(c, 'temperature');
  const humidity = pick(c, 'humidity');
  const inRangeTemp = pick(c, 'in_range_temp', 'inRangeTemp');
  const inRangeHum = pick(c, 'in_range_hum', 'inRangeHum');
  const inRange = pick(c, 'in_range', 'inRange');
  return {
    temperature,
    humidity,
    datee: pick(c, 'datee', 'date', 'timestamp'),
    inRangeTemp: inRangeTemp ?? inTempRange(temperature),
    inRangeHum: inRangeHum ?? inHumRange(humidity),
    inRange: inRange ?? (inTempRange(temperature) && inHumRange(humidity)),
  };
}

export function inTempRange(t) {
  if (t == null || Number.isNaN(Number(t))) return null;
  const n = Number(t);
  return n >= TEMP_MIN && n <= TEMP_MAX;
}

export function inHumRange(h) {
  if (h == null || Number.isNaN(Number(h))) return null;
  const n = Number(h);
  return n >= HUM_MIN && n <= HUM_MAX;
}

export function inComfortRange(t, h) {
  return Boolean(inTempRange(t) && inHumRange(h));
}

export function formatNumber(value, digits = 1) {
  if (value == null || Number.isNaN(Number(value))) return '—';
  return Number(value).toLocaleString('fr-FR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatInt(value) {
  if (value == null || Number.isNaN(Number(value))) return '—';
  return Number(value).toLocaleString('fr-FR', { maximumFractionDigits: 0 });
}

export function formatDateTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
}

export function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
}

export function sortByDate(items, key = 'datee') {
  return [...(items ?? [])].sort((a, b) => {
    const da = new Date(a[key] ?? a.date ?? 0).getTime();
    const db = new Date(b[key] ?? b.date ?? 0).getTime();
    return da - db;
  });
}

export function downsample(arr, max = 240) {
  if (!arr || arr.length <= max) return arr ?? [];
  const step = arr.length / max;
  const out = [];
  for (let i = 0; i < max; i += 1) {
    out.push(arr[Math.min(arr.length - 1, Math.floor(i * step))]);
  }
  const last = arr[arr.length - 1];
  if (out[out.length - 1] !== last) out.push(last);
  return out;
}

export function normalizeMesure(m) {
  return {
    id: pick(m, 'id'),
    datee: pick(m, 'datee', 'date', 'timestamp'),
    temperature: pick(m, 'temperature'),
    humidity: pick(m, 'humidity'),
  };
}

export function normalizeAlert(a) {
  return {
    id: pick(a, 'id'),
    datee: pick(a, 'datee', 'date', 'timestamp'),
    type: pick(a, 'type') ?? 'alerte',
    message: pick(a, 'message') ?? '',
    valeur: pick(a, 'valeur', 'value'),
  };
}

export function normalizePredictionPoint(p) {
  return {
    horizonHours: pick(p, 'horizon_hours', 'horizonHours', 'horizon') ?? 0,
    temperature: pick(p, 'temperature'),
    humidity: pick(p, 'humidity'),
  };
}
