import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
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
  return (
    <div style={TOOLTIP_STYLE} className={styles.tooltip}>
      <p className={styles.tooltipDate}>{label}</p>
      <p>Minorista: <span className={styles.val}>${d.oficial_minorista?.toFixed(2)}</span></p>
      <p>Mayorista: <span className={styles.valDim}>${d.oficial_mayorista?.toFixed(2)}</span></p>
      {d.var_diaria_pct != null && (
        <p>Var. diaria: <span className={d.var_diaria_pct >= 0 ? styles.pos : styles.neg}>
          {d.var_diaria_pct > 0 ? "+" : ""}{d.var_diaria_pct?.toFixed(3)}%
        </span></p>
      )}
    </div>
  );
}

export default function DolarChart() {
  const { data, loading, error } = useAPI("dolar");

  if (loading) return <div className={styles.state}>Cargando...</div>;
  if (error)   return <div className={styles.stateError}>Error: {error}</div>;

  const registros = data.data;
  const ultimo = registros[registros.length - 1];

  return (
    <div className={styles.card}>
      <div className={styles.header}>
        <div>
          <h2 className={styles.title}>TIPO DE CAMBIO</h2>
          <p className={styles.subtitle}>Dólar oficial · $/USD · BCRA</p>
        </div>
        <div className={styles.kpi}>
          <span className={styles.kpiVal}>${ultimo?.oficial_minorista?.toFixed(0)}</span>
          <span className={styles.kpiLabel}>minorista hoy</span>
        </div>
      </div>

      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={registros} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e1e1e" vertical={false} />
          <XAxis
            dataKey="fecha"
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={{ stroke: "#222" }}
            interval={59}
          />
          <YAxis
            tick={{ fill: "#666", fontSize: 11, fontFamily: "IBM Plex Mono" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={v => `$${v.toLocaleString("es-AR")}`}
            width={70}
          />
          <Tooltip content={<CustomTooltip />} />
          <Line
            type="monotone"
            dataKey="oficial_minorista"
            stroke="#f97316"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: "#f97316", stroke: "#0a0a0a", strokeWidth: 2 }}
          />
          <Line
            type="monotone"
            dataKey="oficial_mayorista"
            stroke="#7c3912"
            strokeWidth={1.5}
            dot={false}
            strokeDasharray="4 2"
          />
        </LineChart>
      </ResponsiveContainer>

        <div className={styles.metricas}>
        {[
            { label: "Máximo", val: `$${Math.max(...registros.map(d => d.oficial_minorista)).toLocaleString("es-AR")}` },
            { label: "Mínimo", val: `$${Math.min(...registros.map(d => d.oficial_minorista)).toLocaleString("es-AR")}` },
            { label: "Hace 1 año", val: `$${registros[Math.max(0, registros.length - 261)]?.oficial_minorista?.toLocaleString("es-AR")}` },
            { label: "Variación anual", val: (() => { const hoy = registros[registros.length-1]?.oficial_minorista; const anio = registros[Math.max(0,registros.length-261)]?.oficial_minorista; return `${((hoy-anio)/anio*100).toFixed(1)}%`; })() },
        ].map(m => (
            <div key={m.label} className={styles.metrica}>
            <span className={styles.metricaLabel}>{m.label}</span>
            <span className={styles.metricaVal}>{m.val}</span>
            </div>
        ))}
        </div>

      <p className={styles.source}>Fuente: BCRA API v4.0 · últimos 3 años</p>
    </div>
  );
}