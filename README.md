# ArgData 🇦🇷

Dashboard de indicadores económicos argentinos construido con Python, Node.js y React.  
Proyecto de portfolio personal — datos reales del INDEC, BCRA y Banco Mundial.

## Stack

| Capa | Tecnología |
|------|-----------|
| Scraping | Python 3 + pandas |
| API | Node.js + Express |
| Frontend | React + Vite + Recharts |

## Fuentes de datos

| Indicador | Fuente | Frecuencia |
|-----------|--------|-----------|
| Inflación (IPC) | INDEC / datos.gob.ar | Mensual |
| Tipo de cambio | BCRA API v4.0 | Diaria |
| Comercio exterior | Banco Mundial | Anual |

## Estructura

indecDashboard/
├── backend/
│   ├── scraper/
│   │   ├── inflacion.py
│   │   ├── dolar.py
│   │   ├── comercio.py
│   │   └── run_scrapers.py
│   ├── data/              ← generado por scrapers (no en git)
│   ├── server.js
│   └── requirements.txt
└── frontend/
├── src/
│   ├── components/
│   ├── hooks/
│   └── pages/
└── vite.config.js

## Cómo correr

### 1 — Scrapers
```bash
cd backend
pip install -r requirements.txt
python scraper/run_scrapers.py
```

### 2 — API
```bash
cd backend
npm install
npm start
# http://localhost:3001
```

### 3 — Frontend
```bash
cd frontend
npm install
npm run dev
# http://localhost:5173
```

## Endpoints API

| Ruta | Descripción |
|------|-------------|
| GET /api/inflacion | IPC mensual desde 2016 |
| GET /api/dolar | Tipo de cambio oficial diario |
| GET /api/comercio | Exportaciones e importaciones anuales |
| GET /api/status | Estado de cada dataset |
