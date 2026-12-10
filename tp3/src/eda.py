"""
eda.py — TP3: análisis exploratorio y estacionariedad del gap HAM vs VER.

UBA – LSE – Especialización en IA
Materia: Análisis de Series de Tiempo (Docente: Camilo Argoty)
Autor: Elina Harriet a2217

Solo EDA: sin modelos. Lee los CSV de data/ (sin FastF1 ni internet).
Genera las figuras en outputs/figures/ y el informe outputs/eda_results.md.
"""

from pathlib import Path
import warnings

import matplotlib
matplotlib.use('Agg')  # backend sin pantalla, para guardar PNG desde el notebook
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import acf, pacf, adfuller, kpss

# Directorios del proyecto (relativos a tp3/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'outputs'
FIG_DIR = OUTPUT_DIR / 'figures'
FIG_DIR.mkdir(parents=True, exist_ok=True)

ALFA = 0.05  # nivel de significancia de los tests


# ------------------------------------------------------------------ carga y selección

def load_series():
    """Lee los tres CSV de data/ (completos son pequeños: 56 filas máximo)."""
    full = pd.read_csv(DATA_DIR / 'full_race.csv')
    stint = pd.read_csv(DATA_DIR / 'clean_stint.csv')
    green = pd.read_csv(DATA_DIR / 'race_green.csv')
    return full, stint, green


def select_series(stint, green):
    """Regla de la consigna: clean_stint con >=30 vueltas si no, race_green."""
    n = len(stint)
    if n >= 30:
        motivo = f'clean_stint tiene {n} vueltas (>= 30): es un tramo de persecución limpio y continuo.'
        return stint.copy(), motivo, 'clean_stint'
    motivo = (f'clean_stint solo tiene {n} vueltas (< 30), insuficiente para modelar: '
              f'se usa race_green ({len(green)} vueltas, con pit_dummy) como serie principal '
              f'y clean_stint como zoom de la persecución final.')
    return green.copy(), motivo, 'race_green'


# ------------------------------------------------------------------ figuras

def plot_full_race(full, stint, out_path=None):
    """fig1: gap_s de toda la carrera con pits, SC y tramo de persecución sombreados."""
    fig, ax = plt.subplots(figsize=(12, 5))

    # tramo final de persecución sombreado en verde
    ax.axvspan(stint['LapNumber'].min() - 0.5, stint['LapNumber'].max() + 0.5,
               color='green', alpha=0.10, label='tramo de persecución (clean_stint)')

    # vueltas de pit (entrada o salida de cualquiera de los dos) en naranja
    pits = full.loc[(full['pit_leader'] == 1) | (full['pit_chaser'] == 1), 'LapNumber']
    for lap in pits:
        ax.axvspan(lap - 0.5, lap + 0.5, color='orange', alpha=0.35, label='vuelta de pit' if lap == pits.iloc[0] else None)

    # neutralización (Safety Car / amarilla) en amarillo
    neut = full.loc[full['neutralizacion'] == 1, 'LapNumber']
    for lap in neut:
        ax.axvspan(lap - 0.5, lap + 0.5, color='yellow', alpha=0.30, label='neutralización (SC)' if lap == neut.iloc[0] else None)

    ax.plot(full['LapNumber'], full['gap_s'], color='black', lw=1.2, label='gap_s (HAM − VER)')
    ax.axhline(1.0, color='tab:blue', ls='--', lw=1, label='1,0 s (rango DRS)')
    ax.axhline(1.5, color='tab:red', ls='--', lw=1, label='1,5 s (aire sucio)')

    ax.set_title('Gap vuelta a vuelta — Hamilton vs Verstappen, GP de Baréin 2021')
    ax.set_xlabel('Vuelta')
    ax.set_ylabel('gap_s (segundos, positivo = VER detrás)')
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig1_serie_completa.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def plot_exogenous(main, main_name, out_path=None):
    """fig2: panel vertical de 4 filas (gap_s, delta_tyre_life, track_temp y
    los indicadores binarios drs_lag1 / aero_dirty_lag1)."""
    fig, axes = plt.subplots(4, 1, figsize=(12, 12), sharex=True)

    axes[0].plot(main['LapNumber'], main['gap_s'], color='black', lw=1.2)
    axes[0].axhline(0, color='gray', lw=0.6)
    axes[0].set_ylabel('gap_s (segundos,\npositivo = VER detrás)')

    axes[1].plot(main['LapNumber'], main['delta_tyre_life'], color='tab:purple', lw=1.2)
    axes[1].axhline(0, color='gray', lw=0.8)
    axes[1].set_ylabel('delta_tyre_life\n(líder − perseguidor,\nen vueltas de goma)')
    axes[1].annotate('los saltos coinciden con las paradas:\nla vida de goma se reinicia',
                     xy=(0.015, 0.06), xycoords='axes fraction', fontsize=8,
                     color='dimgray')

    axes[2].plot(main['LapNumber'], main['track_temp'], color='tab:orange', lw=1.2)
    axes[2].set_ylabel('track_temp (°C)')

    axes[3].step(main['LapNumber'], main['drs_lag1'], where='post',
                 color='tab:blue', lw=1.2, label='drs_lag1 (en rango DRS la vuelta anterior)')
    axes[3].step(main['LapNumber'], main['aero_dirty_lag1'], where='post',
                 color='tab:red', lw=1.2, label='aero_dirty_lag1 (aire sucio la vuelta anterior)')
    axes[3].set_ylabel('indicadores (0/1)')
    axes[3].set_ylim(-0.1, 1.35)
    axes[3].legend(fontsize=8, loc='upper right')

    for ax in axes:
        ax.grid(alpha=0.3)
    axes[0].set_title(f'Variables exógenas — serie principal: {main_name}')
    axes[3].set_xlabel('Vuelta')
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig2_exogenas.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def plot_acf_pacf(series, out_path=None):
    """fig3: grilla 2x2 con ACF/PACF de gap_s en nivel y en primera diferencia."""
    s = series.dropna()
    d = s.diff().dropna()
    nlags = min(10, len(s) // 2 - 1)  # regla de la consigna

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    panels = [
        (axes[0, 0], s, 'ACF — nivel'),
        (axes[0, 1], s, 'PACF — nivel'),
        (axes[1, 0], d, 'ACF — 1ª diferencia'),
        (axes[1, 1], d, 'PACF — 1ª diferencia'),
    ]
    for ax, x, titulo in panels:
        if titulo.startswith('ACF'):  # 'PACF' también contiene 'ACF': comparar por prefijo
            vals = acf(x, nlags=nlags, fft=True)
        else:
            vals = pacf(x, nlags=nlags, method='yw')
        lags = np.arange(len(vals))
        ax.bar(lags, vals, color='steelblue', width=0.4)
        # banda de significancia al 5%
        banda = 1.96 / np.sqrt(len(x))
        ax.axhline(banda, color='red', ls='--', lw=0.8)
        ax.axhline(-banda, color='red', ls='--', lw=0.8)
        ax.axhline(0, color='black', lw=0.8)
        ax.set_title(f'{titulo} (nlags={nlags})')
        ax.set_xlabel('Rezago')
        ax.grid(alpha=0.3)

    fig.suptitle('ACF y PACF del gap_s — nivel y primera diferencia', y=1.00)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig3_acf_pacf.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


# ------------------------------------------------------------------ tests de raíz unitaria

def _run_tests(x, serie_name, transform_name):
    """ADF (H0: raíz unitaria) y KPSS (H0: estacionaria) sobre una serie."""
    x = pd.Series(x).dropna()
    rows = []

    stat_adf, p_adf, *_ = adfuller(x, autolag='AIC')
    concl_adf = ('se rechaza H0 → es estacionaria' if p_adf < ALFA
                 else 'no se rechaza H0 → sin evidencia de estacionariedad (raíz unitaria posible)')
    rows.append({'serie': serie_name, 'transformación': transform_name, 'test': 'ADF (H0: raíz unitaria)',
                 'estadístico': stat_adf, 'p-value': p_adf, 'conclusión al 5%': concl_adf})

    with warnings.catch_warnings():
        warnings.simplefilter('ignore')  # kpss avisa cuando el p-value está truncado
        stat_kpss, p_kpss, *_ = kpss(x, regression='c', nlags='auto')
    concl_kpss = ('se rechaza H0 → no es estacionaria' if p_kpss < ALFA
                  else 'no se rechaza H0 → es estacionaria')
    rows.append({'serie': serie_name, 'transformación': transform_name, 'test': 'KPSS (H0: estacionaria)',
                 'estadístico': stat_kpss, 'p-value': p_kpss, 'conclusión al 5%': concl_kpss})
    return rows


def run_unit_root_tests(main, main_name, stint=None, stint_name='clean_stint'):
    """Tests ADF y KPSS en nivel y 1ª diferencia. Si la principal es race_green,
    también sobre clean_stint (los pits generan saltos de nivel que engañan a los tests)."""
    rows = []
    g = main['gap_s']
    rows += _run_tests(g, main_name, 'nivel')
    rows += _run_tests(g.diff(), main_name, '1ª diferencia')

    if main_name == 'race_green' and stint is not None:
        rows += _run_tests(stint['gap_s'], stint_name, 'nivel')
        rows += _run_tests(stint['gap_s'].diff(), stint_name, '1ª diferencia')
    return rows


# ------------------------------------------------------------------ análisis de resultados

def suggest_d(test_rows, main_name):
    """Orden de diferenciación d a partir de los tests de la serie principal."""
    def concl(transform, test):
        for r in test_rows:
            if r['serie'] == main_name and r['transformación'] == transform and r['test'].startswith(test):
                return 'estacionaria' in r['conclusión al 5%'] and 'no es estacionaria' not in r['conclusión al 5%'] \
                    and 'sin evidencia de estacionariedad' not in r['conclusión al 5%']
        return None

    nivel_adf_ok = concl('nivel', 'ADF')      # True si ADF dice estacionaria
    nivel_kpss_ok = concl('nivel', 'KPSS')    # True si KPSS dice estacionaria
    diff_adf_ok = concl('1ª diferencia', 'ADF')
    diff_kpss_ok = concl('1ª diferencia', 'KPSS')

    if nivel_adf_ok and nivel_kpss_ok:
        return 0, 'Ambos tests dicen estacionaria en nivel: no hace falta diferenciar (d=0).'
    if diff_adf_ok and diff_kpss_ok:
        return 1, (f'Para la serie principal ({main_name}): en nivel los tests se contradicen '
                   '(ADF: raíz unitaria posible; KPSS: estacionaria) y en 1ª diferencia ambos '
                   'dan estacionaria → se adopta d=1. En clean_stint los tests son mixtos.')
    if diff_adf_ok or diff_kpss_ok:
        return 1, 'Los tests en 1ª diferencia son mixtos pero mejores que en nivel: usar d=1 como primer intento.'
    return 1, 'Ninguna transformación queda claramente estacionaria: probar d=1 y revisar residuos.'


def candidate_pq(main, main_name):
    """Lectura de ACF/PACF en 1ª diferencia: órdenes p (PACF) y q (ACF) candidatos."""
    d = main['gap_s'].diff().dropna()
    nlags = min(10, len(d) // 2 - 1)
    a = acf(d, nlags=nlags, fft=True)
    p_ = pacf(d, nlags=nlags, method='yw')
    banda = 1.96 / np.sqrt(len(d))

    p_cands = [i for i in range(1, len(p_)) if abs(p_[i]) > banda][:2]
    q_cands = [i for i in range(1, len(a)) if abs(a[i]) > banda][:2]
    if not p_cands:
        p_cands = [0]
    if not q_cands:
        q_cands = [0]

    combos = [(p_cands[0], q_cands[0])]
    if len(p_cands) > 1:
        combos.append((p_cands[1], q_cands[0]))
    if len(q_cands) > 1:
        combos.append((p_cands[0], q_cands[1]))
    return combos[:3], p_cands, q_cands


def descriptive_stats(main):
    """Media, desvío, mínimo y máximo de las variables clave."""
    rows = []
    for col, label in (('gap_s', 'gap_s'), ('delta_tyre_life', 'delta_tyre_life'),
                       ('track_temp', 'track_temp')):
        s = main[col].dropna()
        rows.append({'variable': label, 'media': s.mean(), 'desvío': s.std(),
                     'mínimo': s.min(), 'máximo': s.max()})
    return rows


def correlations(main):
    """Correlación de gap_s y de diff(gap_s) con cada exógena."""
    exog = ['delta_tyre_life', 'track_temp', 'aero_dirty_lag1', 'drs_lag1']
    g = main['gap_s']
    dg = g.diff()
    rows = []
    for col in exog:
        if col not in main.columns:
            continue
        x = main[col]
        rows.append({'exógena': col,
                     'corr(gap_s, x)': g.corr(x),
                     'corr(diff(gap_s), x)': dg.corr(x)})
    return rows


def temp_warning(main):
    """Advertencia si track_temp varía menos de 1 °C (no aporta al modelo)."""
    t = main['track_temp'].dropna()
    rango = t.max() - t.min()
    if rango < 1.0:
        return (f'ADVERTENCIA: track_temp varía solo {rango:.2f} °C (menos de 1 °C) en la serie principal: '
                'casi es constante, conviene sacarla del modelo.')
    return None


# ------------------------------------------------------------------ informe

def _md_table(rows, cols):
    head = '| ' + ' | '.join(cols) + ' |'
    sep = '|' + '|'.join(['---'] * len(cols)) + '|'
    body = []
    for r in rows:
        vals = []
        for c in cols:
            v = r[c]
            vals.append(f'{v:.4f}' if isinstance(v, float) else str(v))
        body.append('| ' + ' | '.join(vals) + ' |')
    return '\n'.join([head, sep] + body)


def write_eda_results(main, main_name, motivo, test_rows, d, d_just, combos,
                      p_cands, q_cands, desc_rows, corr_rows, warning_txt,
                      stint, out_path=None):
    """Escribe outputs/eda_results.md con todo el resultado del EDA."""
    n = len(main)
    vmin, vmax = int(main['LapNumber'].min()), int(main['LapNumber'].max())

    lines = [
        '# EDA — Gap HAM vs VER, GP de Baréin 2021',
        '',
        '## Serie elegida',
        '',
        f'- **Serie principal:** `{main_name}` — {motivo}',
        f'- **N:** {n} vueltas (vuelta {vmin} → {vmax})',
        f'- **Zoom de persecución:** `clean_stint` ({len(stint)} vueltas, '
        f'vuelta {int(stint["LapNumber"].min())} → {int(stint["LapNumber"].max())})',
        '',
        '## Tests de estacionariedad',
        '',
        _md_table(test_rows, ['serie', 'transformación', 'test', 'estadístico', 'p-value', 'conclusión al 5%']),
        '',
        f'## Orden de diferenciación sugerido: d = {d}',
        '',
        f'{d_just}',
        '',
        '## Órdenes p y q candidatos (de ACF/PACF en 1ª diferencia)',
        '',
        f'- PACF con rezagos significativos: {p_cands} → candidatos a **p**',
        f'- ACF con rezagos significativos: {q_cands} → candidatos a **q**',
        f'- Combinaciones a probar (máx. 3): ' + ', '.join(f'(p={p}, q={q})' for p, q in combos),
        '',
        '## Estadísticas descriptivas (serie principal)',
        '',
        _md_table(desc_rows, ['variable', 'media', 'desvío', 'mínimo', 'máximo']),
        '',
        '## Correlaciones con las exógenas',
        '',
        _md_table(corr_rows, ['exógena', 'corr(gap_s, x)', 'corr(diff(gap_s), x)']),
        '',
    ]
    if warning_txt:
        lines += [f'> {warning_txt}', '']

    path = Path(out_path) if out_path else OUTPUT_DIR / 'eda_results.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path
