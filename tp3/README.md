# TP3: Gap HAM vs VER, GP de Baréin 2021

UBA – LSE – Especialización en IA
Materia: Análisis de Series de Tiempo (Docente: Camilo Argoty)
Autor: Eliana Harriet, a2217

Trabajo final: pronóstico vuelta a vuelta de la diferencia de tiempo entre
Hamilton y Verstappen en el GP de Baréin 2021 (datos FastF1).

## Estructura

```
tp3/
├─ 01_extract_and_clean.ipynb   # extracción FastF1 + limpieza
├─ 02_eda.ipynb                 # EDA, tests de estacionariedad (ADF/KPSS)
├─ 03_models.ipynb              # modelos, walk-forward y residuos
├─ src/
│  ├─ extract.py                # lógica de extracción (importada por 01)
│  ├─ clean.py                  # lógica de limpieza (importada por 01)
│  ├─ eda.py                    # lógica del EDA (importada por 02)
│  └─ models.py                 # modelos, métricas y figuras (importada por 03)
├─ data/                        # CSV intermedios (commiteados)
├─ outputs/                     # 3 .md + 6 figuras (regenerados por run_all.sh)
├─ informe/                     # informe LaTeX (main.tex + main.pdf)
├─ cache_fastf1/                # caché de FastF1 (NO se entrega, en .gitignore)
├─ run_all.sh                   # regenera outputs/ completo
└─ TP_3_AST_1.pdf               # enunciado
```

Los notebooks son el punto de entrada. Los `.py` de `src/` solo se importan.

## Cómo correr

```bash
uv sync        # instala las dependencias de pyproject.toml/uv.lock
./run_all.sh   # corre los 3 notebooks en orden y regenera outputs/
```

Requisitos: Python 3.13 + `uv`. Sin internet: la etapa 01 lee
`cache_fastf1/`. Si no existe, la primera corrida descarga los datos de FastF1.

## Informe

El informe (`informe/main.tex`, 10 pp.) no entra en `run_all.sh`. Se
compila aparte, desde `tp3/informe/`:

```bash
latexmk -pdf main.tex   # genera informe/main.pdf
```

Requiere una distribución LaTeX con `babel` español, `tcolorbox` y
`subcaption` (TeX Live o MacTeX completo). Las figuras se referencian desde
`../outputs/figures/`, así que primero corré `./run_all.sh`.

## Presentación

Diapositivas de la defensa en Canva
(https://canva.link/r0vk5ge2ct3mimb). Canva no permite descargarlas sin un
navegador autenticado, así que quedan solo como enlace.

## Determinismo

- Semilla fija `SEED = 42` (`src/models.py`): `random_state=42` en el
  `GradientBoostingRegressor`. `PYTHONHASHSEED=42` en `run_all.sh`.
- ARIMA/ARIMAX (statsmodels) y el naive son determinísticos por construcción.
- Dos corridas de `./run_all.sh` producen bytes idénticos en
  `outputs/*.md` y `outputs/figures/*.png`.

## Resultados

Ver `outputs/model_results.md` (métricas walk-forward, órdenes ARIMA,
coeficientes ARIMAX, residuos) y `outputs/eda_results.md` (selección de serie,
tests de estacionariedad).
