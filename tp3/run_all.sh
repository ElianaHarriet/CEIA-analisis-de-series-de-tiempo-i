#!/usr/bin/env bash
# run_all.sh: TP3, regenera outputs/ completo de forma determinista.
# Autor: Eliana Harriet (a2217)
# Corre los 3 notebooks en orden (extracción, EDA, modelos).
# Uso: ./run_all.sh   (desde tp3/, o desde la raíz del repo)
set -euo pipefail
cd "$(dirname "$0")"

# Entorno determinista: semilla de hash de Python y backend sin pantalla.
export PYTHONHASHSEED=42
export MPLBACKEND=Agg

# 1) Extracción y limpieza (lee cache_fastf1/, no descarga nada si la caché está)
uv run jupyter nbconvert --to notebook --execute --inplace 01_extract_and_clean.ipynb
# 2) EDA y estacionariedad
uv run jupyter nbconvert --to notebook --execute --inplace 02_eda.ipynb
# 3) Modelos, walk-forward y residuos
uv run jupyter nbconvert --to notebook --execute --inplace 03_models.ipynb

echo "OK: outputs/ regenerado (3 notebooks, 7 figuras, 3 .md)"
