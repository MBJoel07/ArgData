"""
comercio.py
Descarga y procesa datos de Intercambio Comercial Argentino (ICA) del INDEC.

ESTRATEGIA:
La API de series de tiempo de datos.gob.ar (apis.datos.gob.ar) está dando 400.
Este script usa el endpoint HTML interactivo del INDEC que expone un JSON
embebido con la serie histórica desde 1986.

URL fuente: https://www.indec.gob.ar/ftp/ica_digital/

Uso:
    python comercio.py

Genera:
    ../data/comercio.json
"""

import requests
import re
import json
import pandas as pd
from datetime import datetime
from pathlib import Path

# ── Configuración ──────────────────────────────────────────────────────────────

OUTPUT_PATH = Path(__file__).parent.parent / "data" / "comercio.json"

# Página interactiva del último ICA publicado
# El INDEC actualiza esta URL mensualmente — este script detecta la última
ICA_INDEX = "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-2-40"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ── Descarga ───────────────────────────────────────────────────────────────────

def obtener_url_ica_digital() -> str:
    """
    Busca en la página del INDEC el link al último reporte ICA digital.
    Devuelve la URL del index HTML del último período publicado.
    """
    print("   Buscando último reporte ICA en INDEC...")
    r = requests.get(ICA_INDEX, headers=HEADERS, timeout=30)
    r.raise_for_status()

    # Buscar links a ica_digital en el HTML
    patron = r'href="(/ftp/ica_digital/[^"]+/)"'
    matches = re.findall(patron, r.text)

    if not matches:
        raise RuntimeError("No se encontraron links ica_digital en la página del INDEC.")

    # El primero suele ser el más reciente
    url = "https://www.indec.gob.ar" + matches[0]
    print(f"   Último ICA: {url}")
    return url

def descargar_serie_historica(url_ica: str) -> list:
    """
    Accede al index del ICA digital y extrae el JSON con la serie histórica.
    El INDEC embebe los datos directamente en el HTML como variable JS.
    """
    r = requests.get(url_ica, headers=HEADERS, timeout=30)
    r.raise_for_status()

    # Buscar JSON embebido con la serie (patrón típico del INDEC)
    # Formato: var data = [{...}, ...]; o similar
    patrones = [
        r'var\s+serieHistorica\s*=\s*(\[.*?\]);',
        r'var\s+data\s*=\s*(\[.*?\]);',
        r'"exportaciones":\s*(\[[\d\.,\s]+\])',
    ]

    for patron in patrones:
        match = re.search(patron, r.text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                continue

    # Si no hay JSON embebido, buscamos el archivo de datos separado
    return descargar_json_externo(url_ica, r.text)

def descargar_json_externo(base_url: str, html: str) -> list:
    """
    Busca un archivo .json o .js referenciado en el HTML y lo descarga.
    """
    # Buscar referencias a archivos de datos
    patron_js = r'src="([^"]*(?:data|series|ica)[^"]*\.js[^"]*)"'
    patron_json = r'href="([^"]*\.json)"'

    for patron in [patron_js, patron_json]:
        matches = re.findall(patron, html, re.IGNORECASE)
        for match in matches:
            url = match if match.startswith("http") else base_url.rstrip("/") + "/" + match.lstrip("/")
            try:
                r = requests.get(url, headers=HEADERS, timeout=15)
                if r.status_code == 200:
                    return r.json()
            except Exception:
                continue

    # Fallback: intentar archivo específico conocido
    raise RuntimeError(
        "No se pudo extraer la serie histórica del INDEC.\n"
        "El INDEC puede haber cambiado el formato de sus reportes.\n"
        "Alternativa manual: descargar el Excel desde:\n"
        "  https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-2-40\n"
        "y colocarlo en backend/data/ica_raw.xlsx"
    )

def cargar_excel_manual() -> pd.DataFrame:
    """
    Fallback: lee el Excel descargado manualmente si existe.
    El usuario puede descargar el archivo desde el INDEC y colocarlo
    en backend/data/ica_raw.xlsx
    """
    excel_path = OUTPUT_PATH.parent / "ica_raw.xlsx"
    if not excel_path.exists():
        raise FileNotFoundError(
            f"No se encontró {excel_path}\n"
            "Descargá el Excel del ICA desde el INDEC y guardalo como backend/data/ica_raw.xlsx"
        )

    print(f"   Cargando Excel manual: {excel_path}")
    # El Excel del INDEC tiene encabezados en las primeras filas — buscar la fila de datos
    df_raw = pd.read_excel(excel_path, header=None)

    # Buscar la fila que contiene "Exportaciones" o similar
    header_row = None
    for i, row in df_raw.iterrows():
        if any("export" in str(v).lower() for v in row.values):
            header_row = i
            break

    if header_row is None:
        raise ValueError("No se encontró la fila de encabezados en el Excel del INDEC.")

    df = pd.read_excel(excel_path, header=header_row)
    return df

# ── Procesamiento ──────────────────────────────────────────────────────────────

def procesar_desde_indec() -> pd.DataFrame:
    """
    Intenta obtener datos del INDEC online.
    Si falla, busca el Excel manual.
    """
    try:
        url_ica = obtener_url_ica_digital()
        datos = descargar_serie_historica(url_ica)

        # Los datos pueden venir en varios formatos según el año del reporte
        # Formato esperado: [{fecha, exportaciones, importaciones}, ...]
        df = pd.DataFrame(datos)

        # Normalizar nombres de columnas
        df.columns = [c.lower().strip() for c in df.columns]

        col_map = {}
        for c in df.columns:
            if "export" in c:
                col_map[c] = "exportaciones"
            elif "import" in c:
                col_map[c] = "importaciones"
            elif "fecha" in c or "period" in c or "mes" in c:
                col_map[c] = "fecha"
        df = df.rename(columns=col_map)

        return df[["fecha", "exportaciones", "importaciones"]].dropna()

    except Exception as e:
        print(f"   Falló descarga online: {e}")
        print("   Intentando Excel manual...")
        return cargar_excel_manual()

def calcular_metricas(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula balanza, cobertura y variaciones interanuales."""
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.sort_values("fecha").reset_index(drop=True)
    df["exportaciones"] = pd.to_numeric(df["exportaciones"], errors="coerce")
    df["importaciones"] = pd.to_numeric(df["importaciones"], errors="coerce")
    df = df.dropna(subset=["exportaciones", "importaciones"])

    df["balanza"] = df["exportaciones"] - df["importaciones"]
    df["exp_var_ia"] = df["exportaciones"].pct_change(periods=12) * 100
    df["imp_var_ia"] = df["importaciones"].pct_change(periods=12) * 100
    df["cobertura"] = (df["exportaciones"] / df["importaciones"]).round(3)

    df["fecha"] = df["fecha"].dt.strftime("%Y-%m")

    return df.round({
        "exportaciones": 1,
        "importaciones": 1,
        "balanza": 1,
        "exp_var_ia": 2,
        "imp_var_ia": 2,
    })

# ── Exportación ────────────────────────────────────────────────────────────────

def exportar(df: pd.DataFrame) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    output = {
        "meta": {
            "fuente": "INDEC — Intercambio Comercial Argentino (ICA)",
            "unidad": "Millones de dólares estadounidenses (USD)",
            "descripcion": {
                "exportaciones": "Exportaciones FOB totales",
                "importaciones": "Importaciones CIF totales",
                "balanza": "Balanza comercial (Exportaciones - Importaciones)",
                "cobertura": "Ratio exportaciones/importaciones",
            },
            "ultima_actualizacion": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "registros": len(df),
        },
        "data": df.to_dict(orient="records"),
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Guardado en: {OUTPUT_PATH}")
    print(f"   Rango: {df['fecha'].iloc[0]} -> {df['fecha'].iloc[-1]}")

# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        print("Descargando comercio exterior desde INDEC...")
        df = procesar_desde_indec()
        df = calcular_metricas(df)
        exportar(df)
        print("OK comercio.py")
    except FileNotFoundError as e:
        print(f"\nACCION REQUERIDA:\n{e}")
        raise
    except Exception as e:
        print(f"Error: {e}")
        raise
