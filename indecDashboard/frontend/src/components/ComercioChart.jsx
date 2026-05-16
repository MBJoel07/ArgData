import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell, ReferenceLine,
} from "recharts";
import { useAPI } from "../hooks/useAPI";
import styles from "./Chart.module.css";

const TOOLTIP_STYLE = {
  backgroundColor: "#1a1a1a",
  border: "1px solid #222",
  borderRadius: "6px",
  fontFamily: "IBM Plex Mono, monospace",
  fontSize: "12px",
  color: "#e5e5e5",
};

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  const d = payload[0]?.payload;
  const superavit = d.balanza >= 0;
  return (
    <div style={TOOLTIP_STYLE} className={styles.tooltip}>
      <p className={styles.tooltipDate}>{label}</p>
      <p>Exportaciones: <span className={styles.val}>USD {d.exportaciones?.toLocaleString("es-AR")}M</span></p>
      <p>Importaciones: <span className={styles.valDim}>USD {d.importaciones?.toLocaleString("es-AR")}M</span></p>
      <p>Balanza: <span className={superavit ? styles.pos : styles.neg}>
        {superavit ? "+" : ""}{d.balanza?.toLocaleString("es-AR")}M
      </span></p>
    </div>
  );
}

export default function ComercioChart() {
  const { data, loading, error } = useAPI("comercio");

  if (loading) return <div className={styles.state}>Cargando...</div>;
  if (error)   return <div className={styles.stateError}>Error: {error}</div>;

  const registros = data.data;
  const ultimo = registros[registros.length - 1];
  const superavit = ultimo?.balanza >= 0;

  const chartData = registros.map(d => ({
    ...d,
    balanza: Math.round(d.balanza),
  }));

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div>
          <h2 className={styles.title}>COMERCIO EXTERIOR</h2>
          <p className={styles.subtitle}>Balanza comercial · Millones USD · Banco Mundial</p>
        </div>
        <div className={styles.kpi}>
          <span className={`${styles.kpiVal} ${superavit ? styles.pos : styles.neg}`}>
            {superavit ? "+" : ""}{ultimo?.balanza?.toLocaleString("es-AR")}M
          </span>
          <span className={styles.kpiLabel}>balanza {ultimo?.fecha}</span>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e1e1e" vertical={false} />
          <XAxis
            dataKey="fecha"
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={{ stroke: "#222" }}
            interval={4}
          />
          <YAxis
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={v => `${(v / 1000).toFixed(0)}B`}
            width={40}
          />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={0} stroke="#444" />
          <Bar dataKey="balanza" radius={[2, 2, 0, 0]} maxBarSize={28}>
            {chartData.map((entry, index) => (
              <Cell
                key={index}
                fill={entry.balanza >= 0 ? "#f97316" : "#ef4444"}
                opacity={0.85}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

        <div className={styles.metricas}>
        {[
            { label: "Mayor superávit", val: `${Math.max(...chartData.map(d => d.balanza)).toLocaleString("es-AR")}M` },
            { label: "Mayor déficit",   val: `${Math.min(...chartData.map(d => d.balanza)).toLocaleString("es-AR")}M` },
            { label: "Exp. último año", val: `USD ${ultimo?.exportaciones?.toLocaleString("es-AR")}M` },
            { label: "Imp. último año", val: `USD ${ultimo?.importaciones?.toLocaleString("es-AR")}M` },
        ].map(m => (
            <div key={m.label} className={styles.metrica}>
            <span className={styles.metricaLabel}>{m.label}</span>
            <span className={styles.metricaVal}>{m.val}</span>
            </div>
        ))}
        </div>

      <p className={styles.source}>Fuente: Banco Mundial · 1995–2024 · frecuencia anual</p>
    </div>
  );
}