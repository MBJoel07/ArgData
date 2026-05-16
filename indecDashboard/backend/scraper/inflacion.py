"""
inflacion.py
Descarga y procesa el IPC (Índice de Precios al Consumidor) del INDEC.
Fuente: API de Series de Tiempo del Ministerio de Economía (datos.gob.ar)
Serie: IPC Nivel General - Base diciembre 2016

Uso:
    python inflacion.py

Genera:
    ../data/inflacion.json
"""

import requests
import pandas as pd
import json
from datetime import datetime
from pathlib import Path

# ── Configuración ──────────────────────────────────────────────────────────────

OUTPUT_PATH = Path(__file__).parent.parent / "data" / "inflacion.json"

# API de Series de Tiempo — sin autenticación, gratuita
# ID de la serie: IPC Nivel General mensual base dic-2016
API_URL = (
    "https://apis.datos.gob.ar/series/api/series/"
    "?ids=148.3_INIVELNAL_DICI_M_26"
    "&limit=120"          # últimos 120 meses (~10 años)
    "&sort=asc"
    "&format=json"
)

# ── Descarga ───────────────────────────────────────────────────────────────────

def descargar_datos() -> list[dict]:
    """Llama a la API y devuelve los datos crudos."""
    print("⬇  Descargando IPC desde datos.gob.ar...")
    r = requests.get(API_URL, timeout=30)
    r.raise_for_status()
    payload = r.json()
    datos = payload.get("data", [])
    print(f"   {len(datos)} registros recibidos.")
    return datos

# ── Procesamiento ──────────────────────────────────────────────────────────────

def procesar(datos: list[dict]) -> pd.DataFrame:
    """
    Convierte la lista cruda en un DataFrame limpio.
    Cada item tiene forma: ["2017-01-01", 101.4]
    """
    df = pd.DataFrame(datos, columns=["fecha", "ipc"])

    # Convertir fecha a datetime y quedarnos solo con año-mes
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.dropna(subset=["ipc"])

    # Calcular variación mensual (inflación mensual %)
    df["var_mensual"] = df["ipc"].pct_change() * 100

    # Calcular variación interanual (mismo mes del año anterior)
    df["var_interanual"] = df["ipc"].pct_change(periods=12) * 100

    # Formatear fecha como string para JSON
    df["fecha"] = df["fecha"].dt.strftime("%Y-%m")

    # Redondear decimales
    df = df.round({"ipc": 2, "var_mensual": 2, "var_interanual": 2})

    return df

# ── Exportación ────────────────────────────────────────────────────────────────

def exportar(df: pd.DataFrame) -> None:
    """Guarda el DataFrame como JSON en backend/data/."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    output = {
        "meta": {
            "fuente": "INDEC / datos.gob.ar - Series de Tiempo",
            "serie": "IPC Nivel General - Base diciembre 2016 = 100",
            "unidad": "Índice / Variación porcentual",
            "ultima_actualizacion": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "registros": len(df),
        },
        "data": df.where(pd.notnull(df), None).to_dict(orient="records"),
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"✅ Guardado en: {OUTPUT_PATH}")
    print(f"   Rango: {df['fecha'].iloc[0]} → {df['fecha'].iloc[-1]}")

# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        datos_crudos = descargar_datos()
        df = procesar(datos_crudos)
        exportar(df)
    except requests.HTTPError as e:
        print(f"❌ Error HTTP: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        raise
