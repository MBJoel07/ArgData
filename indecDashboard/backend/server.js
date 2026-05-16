/**
 * server.js
 * API REST para ArgData — sirve los JSONs generados por los scrapers Python.
 *
 * Endpoints:
 *   GET /api/inflacion   → backend/data/inflacion.json
 *   GET /api/dolar       → backend/data/dolar.json
 *   GET /api/comercio    → backend/data/comercio.json
 *   GET /api/status      → fecha de última actualización de cada JSON
 *
 * Uso:
 *   node server.js          (producción)
 *   node --watch server.js  (desarrollo, reinicia solo al guardar)
 *
 * Puerto: 3001
 * CORS:   habilitado para http://localhost:5173 (Vite)
 */

const express = require("express");
const cors    = require("cors");
const fs      = require("fs");
const path    = require("path");

// ── Configuración ─────────────────────────────────────────────────────────────

const PORT     = 3001;
const DATA_DIR = path.join(__dirname, "data");

const app = express();

// ── Middleware ────────────────────────────────────────────────────────────────

app.use(cors({
  origin: ["http://localhost:5173", "http://127.0.0.1:5173"],
  methods: ["GET"],
}));

app.use(express.json());

// ── Helpers ───────────────────────────────────────────────────────────────────

/**
 * Lee un JSON de backend/data/ y lo devuelve parseado.
 * Lanza un error descriptivo si el archivo no existe todavía.
 */
function leerJSON(nombre) {
  const filePath = path.join(DATA_DIR, `${nombre}.json`);

  if (!fs.existsSync(filePath)) {
    const error = new Error(
      `El archivo ${nombre}.json no existe todavía. ` +
      `Corré primero: python scraper/${nombre}.py`
    );
    error.code = "FILE_NOT_FOUND";
    throw error;
  }

  const raw = fs.readFileSync(filePath, "utf-8");
  const clean = raw.replace(/\bNaN\b/g, "null");
  return JSON.parse(clean);
}

/**
 * Wrapper para los endpoints de datos.
 * Maneja errores de archivo no encontrado y errores inesperados.
 */
function dataEndpoint(nombre) {
  return (req, res) => {
    try {
      const data = leerJSON(nombre);
      res.json(data);
    } catch (err) {
      if (err.code === "FILE_NOT_FOUND") {
        return res.status(404).json({
          error: "datos_no_disponibles",
          mensaje: err.message,
          solucion: `Ejecutá: python scraper/run_scrapers.py`,
        });
      }
      console.error(`[${nombre}] Error inesperado:`, err.message, err.stack);
      res.status(500).json({
        error: "error_interno",
        mensaje: "Error al leer los datos.",
      });
    }
  };
}

// ── Endpoints de datos ────────────────────────────────────────────────────────

app.get("/api/inflacion", dataEndpoint("inflacion"));
app.get("/api/dolar",     dataEndpoint("dolar"));
app.get("/api/comercio",  dataEndpoint("comercio"));

// ── Endpoint de status ────────────────────────────────────────────────────────

/**
 * GET /api/status
 * Devuelve el estado de cada JSON: si existe, cuándo se actualizó, y cuántos registros tiene.
 */
app.get("/api/status", (req, res) => {
  const datasets = ["inflacion", "dolar", "comercio"];

  const status = datasets.map((nombre) => {
    const filePath = path.join(DATA_DIR, `${nombre}.json`);

    if (!fs.existsSync(filePath)) {
      return {
        dataset: nombre,
        disponible: false,
        mensaje: `Falta correr python scraper/${nombre}.py`,
      };
    }

    try {
      const raw = fs.readFileSync(filePath, "utf-8");
      const data = JSON.parse(raw.replace(/\bNaN\b/g, "null"));
      const stat = fs.statSync(filePath);

      return {
        dataset: nombre,
        disponible: true,
        ultima_actualizacion: data.meta?.ultima_actualizacion ?? null,
        registros: data.meta?.registros ?? data.data?.length ?? null,
        archivo_modificado: stat.mtime.toISOString(),
      };
    } catch {
      return {
        dataset: nombre,
        disponible: false,
        mensaje: "El archivo existe pero no se pudo leer.",
      };
    }
  });

  res.json({
    api: "ArgData",
    version: "1.0.0",
    puerto: PORT,
    datasets: status,
  });
});

// ── 404 para rutas desconocidas ───────────────────────────────────────────────

app.use((req, res) => {
  res.status(404).json({
    error: "ruta_no_encontrada",
    mensaje: `La ruta ${req.method} ${req.path} no existe.`,
    rutas_disponibles: [
      "GET /api/inflacion",
      "GET /api/dolar",
      "GET /api/comercio",
      "GET /api/status",
    ],
  });
});

// ── Arranque ──────────────────────────────────────────────────────────────────

app.listen(PORT, () => {
  console.log(`\nArgData API corriendo en http://localhost:${PORT}`);
  console.log(`\nEndpoints disponibles:`);
  console.log(`  GET http://localhost:${PORT}/api/inflacion`);
  console.log(`  GET http://localhost:${PORT}/api/dolar`);
  console.log(`  GET http://localhost:${PORT}/api/comercio`);
  console.log(`  GET http://localhost:${PORT}/api/status`);
  console.log(`\nPresioná Ctrl+C para detener.\n`);
});
