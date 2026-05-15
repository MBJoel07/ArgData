"""
run_scrapers.py
Ejecuta los tres scrapers en orden y reporta el resultado.

Uso:
    python scraper/run_scrapers.py   (desde backend/)
    python run_scrapers.py           (desde scraper/)
"""

import subprocess
import sys
from pathlib import Path

SCRAPERS_DIR = Path(__file__).parent
SCRAPERS = ["inflacion.py", "dolar.py", "comercio.py"]

def run(script: str) -> bool:
    print(f"\n{'─'*50}")
    print(f"Ejecutando {script}")
    print(f"{'─'*50}")
    result = subprocess.run(
        [sys.executable, str(SCRAPERS_DIR / script)],
    )
    if result.returncode != 0:
        print(f"FALLO: {script} terminó con error (código {result.returncode})")
        return False
    return True

if __name__ == "__main__":
    errores = []
    for scraper in SCRAPERS:
        ok = run(scraper)
        if not ok:
            errores.append(scraper)

    print(f"\n{'='*50}")
    if errores:
        print(f"Terminado con errores en: {', '.join(errores)}")
        sys.exit(1)
    else:
        print("Todos los scrapers completados exitosamente.")
        print("JSONs en backend/data/")
        sys.exit(0)
