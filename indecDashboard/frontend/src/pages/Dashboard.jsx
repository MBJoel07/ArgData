import { useState } from "react";
import { useAPI } from "../hooks/useAPI";
import InflacionChart from "../components/InflacionChart";
import DolarChart from "../components/DolarChart";
import ComercioChart from "../components/ComercioChart";
import styles from "./Dashboard.module.css";

const SECCIONES = [
  { id: "inflacion", label: "Inflación",         icon: "▲" },
  { id: "dolar",     label: "Tipo de Cambio",    icon: "◈" },
  { id: "comercio",  label: "Comercio Exterior", icon: "⬡" },
];

function StatusDot({ disponible }) {
  return (
    <span
      className={styles.dot}
      style={{ background: disponible ? "#22c55e" : "#ef4444" }}
      title={disponible ? "Disponible" : "Sin datos"}
    />
  );
}

export default function Dashboard() {
  const [activa, setActiva] = useState("inflacion");
  const { data: status } = useAPI("status");

  const datasets = status?.datasets ?? [];
  const getStatus = (id) => datasets.find((d) => d.dataset === id) ?? { disponible: false };

  return (
    <div className={styles.layout}>

      {/* ── Sidebar ─────────────────────────────────── */}
      <aside className={styles.sidebar}>
        <div className={styles.brand}>
          <span className={styles.brandName}>ArgData</span>
          <span className={styles.brandSub}>Dashboard Económico</span>
        </div>

        <nav className={styles.nav}>
          {SECCIONES.map((s) => {
            const st = getStatus(s.id);
            return (
              <button
                key={s.id}
                className={`${styles.navItem} ${activa === s.id ? styles.navActive : ""}`}
                onClick={() => setActiva(s.id)}
              >
                <span className={styles.navIcon}>{s.icon}</span>
                <span className={styles.navLabel}>{s.label}</span>
                <StatusDot disponible={st.disponible} />
              </button>
            );
          })}
        </nav>

        <div className={styles.sidebarFooter}>
          <p className={styles.footerText}>Datos públicos</p>
          <p className={styles.footerText}>INDEC · BCRA · Banco Mundial</p>
          <a href="https://github.com/MBJoel07" target="_blank" rel="noopener noreferrer" className={styles.footerLink}>
            @MBJoel07
          </a>
        </div>
      </aside>

      {/* ── Main ────────────────────────────────────── */}
      <main className={styles.main}>
        <header className={styles.pageHeader}>
          <div>
            <h1 className={styles.pageTitle}>
              {SECCIONES.find((s) => s.id === activa)?.label}
            </h1>
            <p className={styles.pageSubtitle}>Argentina · datos actualizados</p>
          </div>
          {status && (
            <div className={styles.lastUpdate}>
              <span className={styles.updateLabel}>última actualización</span>
              <span className={styles.updateVal}>
                {getStatus(activa).ultima_actualizacion ?? "—"}
              </span>
            </div>
          )}
        </header>

        <div className={styles.content}>
        <div key={activa} className={styles.fadeIn}>
            {activa === "inflacion" && <InflacionChart />}
            {activa === "dolar"     && <DolarChart />}
            {activa === "comercio"  && <ComercioChart />}
        </div>
        </div>
      </main>

    </div>
  );
}