"""
comercio.py
Descarga y procesa datos de comercio exterior de Argentina.
Fuente: API del Banco Mundial (World Bank Open Data)

Indicadores usados:
  - NE.EXP.GNFS.CD : Exportaciones de bienes y servicios (USD corrientes)
  - NE.IMP.GNFS.CD : Importaciones de bienes y servicios (USD corrientes)

Frecuencia: anual (el Banco Mundial no publica datos mensuales de comercio)
Rango: últimos 30 años disponibles

Uso:
    python comercio.py

Genera:
    ../data/comercio.json
"""

import requests
import pandas as pd
import json
from datetime import datetime
from pathlib import Path

# ── Configuración ──────────────────────────────────────────────────────────────

OUTPUT_PATH = Path(__file__).parent.parent / "data" / "comercio.json"

WORLD_BANK_BASE = "https://api.worldbank.org/v2/country/AR/indicator"

INDICADORES = {
    "exportaciones": "NE.EXP.GNFS.CD",
    "importaciones": "NE.IMP.GNFS.CD",
}

ANIOS = 30

# ── Descarga ───────────────────────────────────────────────────────────────────

def descargar_indicador(nombre: str, codigo: str) -> pd.DataFrame:
    """
    Descarga un indicador del Banco Mundial para Argentina.
    La API devuelve datos paginados en JSON.
    """
    print(f"   Descargando '{nombre}' ({codigo})...")

    url = (
        f"{WORLD_BANK_BASE}/{codigo}"
        f"?format=json&per_page=100&mrv={ANIOS}"
    )

    r = requests.get(url, timeout=30)
    r.raise_for_status()

    payload = r.json()
    # El Banco Mundial devuelve [metadata, datos]
    if len(payload) < 2:
        raise ValueError(f"Respuesta inesperada para {codigo}")

    registros = payload[1]
    if not registros:
        raise ValueError(f"Sin datos para {codigo}")

    df = pd.DataFrame([
        {"fecha": int(item["date"]), nombre: item["value"]}
        for item in registros
        if item["value"] is not None
    ])

    df = df.sort_values("fecha").reset_index(drop=True)
    print(f"   {len(df)} registros ({df['fecha'].iloc[0]}–{df['fecha'].iloc[-1]}).")
    return df

# ── Procesamiento ──────────────────────────────────────────────────────────────

def procesar() -> pd.DataFrame:
    print("Descargando comercio exterior desde Banco Mundial...")
    frames = []
    for nombre, codigo in INDICADORES.items():
        df = descargar_indicador(nombre, codigo)
        frames.append(df)

    df_merged = frames[0]
    for df in frames[1:]:
        df_merged = df_merged.merge(df, on="fecha", how="inner")

    df_merged = df_merged.sort_values("fecha").reset_index(drop=True)

    # Convertir a millones de USD para legibilidad
    df_merged["exportaciones"] = (df_merged["exportaciones"] / 1e6).round(1)
    df_merged["importaciones"] = (df_merged["importaciones"] / 1e6).round(1)

    df_merged["balanza"]    = (df_merged["exportaciones"] - df_merged["importaciones"]).round(1)
    df_merged["cobertura"]  = (df_merged["exportaciones"] / df_merged["importaciones"]).round(3)
    df_merged["exp_var_ia"] = (df_merged["exportaciones"].pct_change() * 100).round(2)
    df_merged["imp_var_ia"] = (df_merged["importaciones"].pct_change() * 100).round(2)

    # Fecha como string año
    df_merged["fecha"] = df_merged["fecha"].astype(str)

    return df_merged

# ── Exportación ────────────────────────────────────────────────────────────────

def exportar(df: pd.DataFrame) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    output = {
        "meta": {
            "fuente": "Banco Mundial — World Bank Open Data API",
            "pais": "Argentina (AR)",
            "frecuencia": "Anual",
            "unidad": "Millones de USD corrientes",
            "nota": (
                "El INDEC solo publica datos mensuales de ICA en PDF. "
                "Se usa el Banco Mundial como fuente de serie histórica anual."
            ),
            "indicadores": {
                "exportaciones": "NE.EXP.GNFS.CD — Exportaciones de bienes y servicios",
                "importaciones": "NE.IMP.GNFS.CD — Importaciones de bienes y servicios",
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
        print("OK comercio.py")
    except requests.HTTPError as e:
        print(f"Error HTTP: {e}")
        raise
    except Exception as e:
        print(f"Error: {e}")
        raise
