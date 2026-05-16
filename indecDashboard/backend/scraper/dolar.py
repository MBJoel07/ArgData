"""
dolar.py
Descarga y procesa cotizaciones del dólar desde la API pública del BCRA v4.0.

Variables usadas:
  - Variable 4:  Tipo de cambio minorista ($ por USD) — dólar oficial
  - Variable 5:  Tipo de cambio mayorista ($ por USD)

NOTA: La API v2.0 fue deprecada el 01/06/2025.
      Este script usa la v4.0: api.bcra.gob.ar/estadisticas/v4.0/monetarias/{id}

Uso:
    python dolar.py

Genera:
    ../data/dolar.json
"""

import requests
import pandas as pd
import json
from datetime import datetime, timedelta
from pathlib import Path

# ── Configuración ──────────────────────────────────────────────────────────────

OUTPUT_PATH = Path(__file__).parent.parent / "data" / "dolar.json"

# v4.0 — nuevo endpoint
BCRA_BASE = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"

ANIOS_ATRAS = 3

VARIABLES = {
    "oficial_minorista": 4,
    "oficial_mayorista": 5,
}

# ── Helpers ────────────────────────────────────────────────────────────────────

def rangos_anuales(anios: int) -> list:
    """Genera rangos de ~11 meses para no exceder el límite de la API."""
    hoy = datetime.now()
    rangos = []
    for i in range(anios):
        hasta = hoy - timedelta(days=365 * i)
        desde = hasta - timedelta(days=364)
        rangos.append((
            desde.strftime("%Y-%m-%d"),
            hasta.strftime("%Y-%m-%d"),
        ))
    return list(reversed(rangos))

# ── Descarga ───────────────────────────────────────────────────────────────────

def descargar_variable(nombre: str, id_variable: int) -> pd.DataFrame:
    """
    Descarga una variable del BCRA v4.0 por rangos anuales.
    En v4.0 la respuesta tiene estructura diferente a v2.0:
      results: [ { idVariable, detalle: [{fecha, valor}, ...] } ]
    """
    print(f"   Descargando '{nombre}' (var {id_variable}) — API v4.0...")
    todos = []

    for desde, hasta in rangos_anuales(ANIOS_ATRAS):
        url = f"{BCRA_BASE}/{id_variable}?desde={desde}&hasta={hasta}&limit=1000"
        r = requests.get(url, timeout=30)

        if r.status_code != 200:
            print(f"   Advertencia: {r.status_code} para rango {desde}/{hasta}")
            continue

        payload = r.json()
        # v4.0: results es lista de objetos con 'detalle'
        results = payload.get("results", [])
        for item in results:
            detalle = item.get("detalle", [])
            todos.extend(detalle)

    if not todos:
        raise ValueError(f"No se obtuvieron datos para variable {id_variable}")

    df = pd.DataFrame(todos)  # columnas: fecha, valor
    df.rename(columns={"valor": nombre}, inplace=True)
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.drop_duplicates(subset="fecha").sort_values("fecha").reset_index(drop=True)

    print(f"   {len(df)} registros.")
    return df

# ── Procesamiento ──────────────────────────────────────────────────────────────

def procesar() -> pd.DataFrame:
    print("Descargando tipo de cambio desde BCRA v4.0...")
    frames = []
    for nombre, id_var in VARIABLES.items():
        df = descargar_variable(nombre, id_var)
        frames.append(df)

    df_merged = frames[0]
    for df in frames[1:]:
        df_merged = df_merged.merge(df, on="fecha", how="outer")

    df_merged = df_merged.sort_values("fecha").reset_index(drop=True)

    df_merged["var_diaria_pct"] = (
        df_merged["oficial_minorista"].pct_change() * 100
    ).round(2)

    df_merged["brecha_pct"] = (
        (df_merged["oficial_minorista"] - df_merged["oficial_mayorista"])
        / df_merged["oficial_mayorista"]
        * 100
    ).round(2)

    df_merged["fecha"] = df_merged["fecha"].dt.strftime("%Y-%m-%d")
    df_merged = df_merged.round({"oficial_minorista": 2, "oficial_mayorista": 2})

    return df_merged

# ── Exportación ────────────────────────────────────────────────────────────────

def exportar(df: pd.DataFrame) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    output = {
        "meta": {
            "fuente": "Banco Central de la República Argentina (BCRA) — API v4.0",
            "endpoint": BCRA_BASE,
            "nota": "API v2.0 deprecada el 01/06/2025. Migrado a v4.0.",
            "variables": {
                "oficial_minorista": "Tipo de cambio minorista ($/USD) — Variable 4",
                "oficial_mayorista": "Tipo de cambio mayorista ($/USD) — Variable 5",
            },
            "ultima_actualizacion": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "registros": len(df),
        },
        "data": df.where(pd.notnull(df), None).to_dict(orient="records"),
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Guardado en: {OUTPUT_PATH}")
    print(f"   Rango: {df['fecha'].iloc[0]} -> {df['fecha'].iloc[-1]}")

# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        df = procesar()
        exportar(df)
        print("OK dolar.py")
    except requests.HTTPError as e:
        print(f"Error HTTP: {e}")
        raise
    except Exception as e:
        print(f"Error: {e}")
        raise
