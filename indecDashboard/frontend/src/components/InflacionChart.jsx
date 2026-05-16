import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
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
  const d = payload[0].payload;
  return (
    <div style={TOOLTIP_STYLE} className={styles.tooltip}>
      <p className={styles.tooltipDate}>{label}</p>
      <p>IPC: <span className={styles.val}>{d.ipc?.toFixed(1)}</span></p>
      {d.var_mensual != null && (
        <p>Mensual: <span className={d.var_mensual >= 0 ? styles.pos : styles.neg}>
          {d.var_mensual > 0 ? "+" : ""}{d.var_mensual?.toFixed(2)}%
        </span></p>
      )}
      {d.var_interanual != null && (
        <p>Interanual: <span className={d.var_interanual >= 0 ? styles.pos : styles.neg}>
          {d.var_interanual?.toFixed(1)}%
        </span></p>
      )}
    </div>
  );
}

export default function InflacionChart() {
  const { data, loading, error } = useAPI("inflacion");

  if (loading) return <div className={styles.state}>Cargando...</div>;
  if (error)   return <div className={styles.stateError}>Error: {error}</div>;

  const registros = data.data.filter(d => d.var_mensual != null);
  const ultimo = registros[registros.length - 1];

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div>
          <h2 className={styles.title}>INFLACIÓN</h2>
          <p className={styles.subtitle}>IPC Nivel General · Base dic 2016</p>
        </div>
        <div className={styles.kpi}>
          <span className={styles.kpiVal}>{ultimo?.var_mensual?.toFixed(1)}%</span>
          <span className={styles.kpiLabel}>último mes</span>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={registros} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="gradInflacion" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor="#f97316" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#f97316" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e1e1e" vertical={false} />
          <XAxis
            dataKey="fecha"
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={{ stroke: "#222" }}
            interval={11}
          />
          <YAxis
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={v => `${v}%`}
            width={45}
          />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={0} stroke="#333" strokeDasharray="3 3" />
          <Area
            type="monotone"
            dataKey="var_mensual"
            stroke="#f97316"
            strokeWidth={2}
            fill="url(#gradInflacion)"
            dot={false}
            activeDot={{ r: 4, fill: "#f97316", stroke: "#0a0a0a", strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>

    <div className={styles.metricas}>
    {[
        { label: "Máximo mensual", val: `${Math.max(...registros.map(d => d.var_mensual)).toFixed(1)}%` },
        { label: "Mínimo mensual", val: `${Math.min(...registros.map(d => d.var_mensual)).toFixed(1)}%` },
        { label: "Promedio mensual", val: `${(registros.reduce((a, d) => a + d.var_mensual, 0) / registros.length).toFixed(1)}%` },
        { label: "Último interanual", val: `${registros[registros.length - 1]?.var_interanual?.toFixed(1)}%` },
    ].map(m => (
        <div key={m.label} className={styles.metrica}>
        <span className={styles.metricaLabel}>{m.label}</span>
        <span className={styles.metricaVal}>{m.val}</span>
        </div>
    ))}
    </div>

      <p className={styles.source}>Fuente: INDEC / datos.gob.ar</p>
    </div>
  );
}