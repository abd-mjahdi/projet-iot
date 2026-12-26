import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import {
  downsample,
  formatTime,
  HUM_MAX,
  HUM_MIN,
  inComfortRange,
  normalizeMesure,
  sortByDate,
  TEMP_MAX,
  TEMP_MIN,
} from '../utils.js';

const TOOLTIP_STYLE = {
  background: '#FFFbf3',
  border: '1px solid #D8E2DC',
  borderRadius: 12,
  fontSize: 13,
};

function ChartCard({ title, subtitle, children }) {
  return (
    <article className="card chart-card">
      <header className="card-head">
        <h3>{title}</h3>
        {subtitle && <span className="muted">{subtitle}</span>}
      </header>
      {children}
    </article>
  );
}

export default function Charts({ mesures }) {
  const series = downsample(
    sortByDate((mesures ?? []).map(normalizeMesure)).map((m) => ({
      ...m,
      time: formatTime(m.datee),
      ts: new Date(m.datee).getTime(),
      confort: inComfortRange(m.temperature, m.humidity) ? 1 : 0,
    })),
  );

  if (!series.length) {
    return (
      <section className="charts-section">
        <header className="section-head">
          <h2>Graphiques 24 heures</h2>
        </header>
        <div className="card empty-state">
          <p>Pas encore de mesures. Le capteur DHT11 n’a pas encore enregistré de données.</p>
        </div>
      </section>
    );
  }

  return (
    <section className="charts-section">
      <header className="section-head">
        <h2>Graphiques 24 heures</h2>
        <p className="muted">{series.length} points affichés</p>
      </header>

      <div className="charts-grid">
        <ChartCard title="Température" subtitle="Bande de confort 18–26 °C">
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={series} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#D8E2DC" />
                <XAxis dataKey="time" tick={{ fill: '#52796F', fontSize: 11 }} minTickGap={28} />
                <YAxis
                  tick={{ fill: '#2D6A4F', fontSize: 12 }}
                  unit="°"
                  width={40}
                  domain={['auto', 'auto']}
                />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  formatter={(v) => [`${v} °C`, 'Température']}
                  labelFormatter={(_, pts) => pts?.[0]?.payload?.datee ?? ''}
                />
                <ReferenceArea y1={TEMP_MIN} y2={TEMP_MAX} fill="#95D5B2" fillOpacity={0.22} />
                <ReferenceLine y={TEMP_MIN} stroke="#2D6A4F" strokeDasharray="4 4" />
                <ReferenceLine y={TEMP_MAX} stroke="#2D6A4F" strokeDasharray="4 4" />
                <Line
                  type="monotone"
                  dataKey="temperature"
                  name="Température"
                  stroke="#1B4332"
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Humidité" subtitle="Bande de confort 40–60 %">
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={series} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#D8E2DC" />
                <XAxis dataKey="time" tick={{ fill: '#52796F', fontSize: 11 }} minTickGap={28} />
                <YAxis
                  tick={{ fill: '#40916C', fontSize: 12 }}
                  unit="%"
                  width={42}
                  domain={['auto', 'auto']}
                />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  formatter={(v) => [`${v} %`, 'Humidité']}
                  labelFormatter={(_, pts) => pts?.[0]?.payload?.datee ?? ''}
                />
                <ReferenceArea y1={HUM_MIN} y2={HUM_MAX} fill="#95D5B2" fillOpacity={0.22} />
                <ReferenceLine y={HUM_MIN} stroke="#2D6A4F" strokeDasharray="4 4" />
                <ReferenceLine y={HUM_MAX} stroke="#2D6A4F" strokeDasharray="4 4" />
                <Line
                  type="monotone"
                  dataKey="humidity"
                  name="Humidité"
                  stroke="#40916C"
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Confort dans le temps" subtitle="1 = dans la zone, 0 = hors plage">
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={220}>
              <ComposedChart data={series} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#D8E2DC" />
                <XAxis dataKey="time" tick={{ fill: '#52796F', fontSize: 11 }} minTickGap={28} />
                <YAxis
                  domain={[0, 1]}
                  ticks={[0, 1]}
                  tickFormatter={(v) => (v === 1 ? 'Dans' : 'Hors')}
                  tick={{ fill: '#52796F', fontSize: 11 }}
                  width={48}
                />
                <Tooltip
                  contentStyle={TOOLTIP_STYLE}
                  formatter={(v) => [v === 1 ? 'Dans la zone' : 'Hors plage', 'Confort']}
                />
                <Area type="stepAfter" dataKey="confort" stroke="none" fill="#95D5B2" fillOpacity={0.35} />
                <Line
                  type="stepAfter"
                  dataKey="confort"
                  name="Confort"
                  stroke="#2D6A4F"
                  strokeWidth={2}
                  dot={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Humidité vs température" subtitle="Nuage des 24 dernières heures">
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={260}>
              <ScatterChart margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#D8E2DC" />
                <XAxis
                  type="number"
                  dataKey="temperature"
                  name="Température"
                  unit="°C"
                  tick={{ fill: '#52796F', fontSize: 12 }}
                  domain={['auto', 'auto']}
                />
                <YAxis
                  type="number"
                  dataKey="humidity"
                  name="Humidité"
                  unit="%"
                  tick={{ fill: '#52796F', fontSize: 12 }}
                  domain={['auto', 'auto']}
                />
                <ZAxis range={[40, 40]} />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  contentStyle={TOOLTIP_STYLE}
                  formatter={(v, name) => [
                    name === 'Température' ? `${v} °C` : `${v} %`,
                    name,
                  ]}
                />
                <ReferenceArea
                  x1={TEMP_MIN}
                  x2={TEMP_MAX}
                  y1={HUM_MIN}
                  y2={HUM_MAX}
                  fill="#95D5B2"
                  fillOpacity={0.2}
                  stroke="#2D6A4F"
                  strokeOpacity={0.4}
                />
                <Scatter name="Mesures" data={series} fill="#1B4332" fillOpacity={0.7} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>
    </section>
  );
}
