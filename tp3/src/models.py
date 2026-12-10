"""
models.py — TP3: modelos, evaluación walk-forward y residuos del gap HAM vs VER.

UBA – LSE – Especialización en IA
Materia: Análisis de Series de Tiempo (Docente: Camilo Argoty)
Autor: Elina Harriet a2217

Solo lectura de CSV de data/ (sin FastF1 ni internet).
Modelos: Naive, ARIMA, ARIMAX y GradientBoostingRegressor (scikit-learn).
Semilla fija en 42.
"""

import re
import warnings
from pathlib import Path

import matplotlib
matplotlib.use('Agg')  # backend sin pantalla, para guardar PNG desde el notebook
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats as scipy_stats
from sklearn.ensemble import GradientBoostingRegressor
from statsmodels.graphics.gofplots import qqplot
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.stattools import jarque_bera
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import acf

SEED = 42  # semilla aleatoria fija (GBR)
ALFA = 0.05
MODELS = ('naive', 'arima', 'arimax', 'gbr')

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'outputs'
FIG_DIR = OUTPUT_DIR / 'figures'
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Justificación de la métrica: NO se usa MAPE porque el gap se acerca a 0 en varias
# vueltas (cruza el cero), y al dividir por un valor casi nulo la métrica explota.
# En su lugar: MAE, RMSE y MASE (escalado por el error del naive en entrenamiento).


# ------------------------------------------------------------------ configuración y datos

def read_eda_config():
    """Lee de outputs/eda_results.md la serie principal, el orden d y si track_temp
    fue descartada (advertencia de var < 1 °C)."""
    text = (OUTPUT_DIR / 'eda_results.md').read_text(encoding='utf-8')
    serie = re.search(r'Serie principal:\*\* `(\w+)`', text).group(1)
    d = int(re.search(r'd = (\d)', text).group(1))
    # track_temp se excluye del modelo solo si el EDA la descartó explícitamente
    temp_descartada = bool(re.search(r'ADVERTENCIA: track_temp', text))
    candidatos = re.findall(r'\(p=(\d+), q=(\d+)\)', text)
    return {'serie': serie, 'd': d, 'temp_descartada': temp_descartada,
            'candidatos_eda': [(int(p), int(q)) for p, q in candidatos]}


def load_main(cfg):
    """Carga el CSV de la serie principal (small: <= 56 filas).

    ANTI-FUGA: track_temp se rezaga a t−1. En el fit, la temperatura medida al
    final de la vuelta t no debe usarse para explicar el gap de esa misma vuelta
    (en pronóstico no se conoce hasta que la vuelta termina).
    """
    df = pd.read_csv(DATA_DIR / f"{cfg['serie']}.csv")
    if 'track_temp' in df.columns:
        temp = df['track_temp']
        df['track_temp'] = temp.shift(1)
        # primera fila: no existe t−1 en la serie; se usa el valor más antiguo
        # (el de la propia vuelta, la más vieja del dataset: sin información futura)
        df.loc[df.index[0], 'track_temp'] = temp.iloc[0]
    return df


def split_chrono(df, frac=0.7):
    """División cronológica: primer 70 % entrenamiento, resto evaluación."""
    n = len(df)
    n_train = int(n * frac)
    return df.iloc[:n_train].reset_index(drop=True), df.iloc[n_train:].reset_index(drop=True)


def _lap_ranges(laps):
    """Vueltas como tramos contiguos: [40,41,42,43,46..56] → '40 → 43 y 46 → 56'."""
    vals = sorted({int(v) for v in laps})
    tramos, ini, prev = [], None, None
    for v in vals:
        if ini is None:
            ini = prev = v
        elif v == prev + 1:
            prev = v
        else:
            tramos.append((ini, prev))
            ini = prev = v
    if ini is not None:
        tramos.append((ini, prev))
    return ' y '.join(f'{a}' if a == b else f'{a} → {b}' for a, b in tramos)


def split_note(train, eval_df):
    """Texto con el rango de vueltas de cada parte (tramos si no es contiguo)."""
    return (f"entrenamiento: vueltas {_lap_ranges(train['LapNumber'])} "
            f"({len(train)} vueltas, 70 %) | "
            f"evaluación: vueltas {_lap_ranges(eval_df['LapNumber'])} "
            f"({len(eval_df)} vueltas, 30 %)")


def exog_cols_for(df, cfg):
    """Columnas exógenas para ARIMAX y GBR: delta_tyre_life, aero_dirty_lag1,
    drs_lag1, track_temp (solo si el EDA no la descartó) y pit_dummy (solo si la
    serie principal es race_green)."""
    cols = ['delta_tyre_life', 'aero_dirty_lag1', 'drs_lag1']
    if not cfg['temp_descartada'] and 'track_temp' in df.columns:
        cols.append('track_temp')
    if cfg['serie'] == 'race_green' and 'pit_dummy' in df.columns:
        cols.append('pit_dummy')
    return cols


# ------------------------------------------------------------------ modelos base

def naive_forecast(y_origin, h):
    """Naive: el pronóstico a h pasos es el último valor observado (línea base)."""
    return [float(y_origin)] * h, [np.nan] * h, [np.nan] * h


def fit_arima_grid(train, d):
    """Grilla ARIMA: (p,q) en {(0,0),(0,1),(1,0),(1,1)} × con/sin deriva.
    Si d=1 la deriva es trend='t'; si d=0, trend='c'. Reporta AIC y BIC de las 8
    combinaciones y devuelve la ganadora por AIC."""
    trends = [('t', 'con deriva'), (None, 'sin deriva')] if d == 1 else \
             [('c', 'con constante'), (None, 'sin constante')]
    rows = []
    results = {}
    y = train['gap_s']
    for p in (0, 1):
        for q in (0, 1):
            for trend, tlabel in trends:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    res = ARIMA(y, order=(p, d, q), trend=trend).fit()
                rows.append({'p': p, 'd': d, 'q': q, 'tendencia': tlabel,
                             'AIC': res.aic, 'BIC': res.bic})
                results[(p, q, trend)] = res
    grid = pd.DataFrame(rows)
    best = grid.loc[grid['AIC'].idxmin()]
    p_best, q_best = int(best['p']), int(best['q'])
    trend_code = 't' if best['tendencia'] == 'con deriva' else \
                 ('c' if best['tendencia'] == 'con constante' else None)
    winner_order = (p_best, d, q_best)  # orden ARIMA (p, d, q) de la ganadora
    return grid, results[(p_best, q_best, trend_code)], winner_order, best['tendencia']


# ------------------------------------------------------------------ GBR autorregresivo

_GBR_FEATURES = ['diff_lag1', 'diff_lag2', 'diff_lag3',
                 'aero_dirty_lag1', 'drs_lag1', 'delta_tyre_life',
                 'track_temp', 'pit_dummy']


def _gbr_dataset(df, upto):
    """Features para el GBR sobre diff(gap): rezagos 1-3 de diff + exógenas.
    El target en t usa información conocida en t-1 (aero/drs dependen del gap de t-1)."""
    g = df['gap_s'].values
    d = np.diff(g, prepend=np.nan)
    rows, targets = [], []
    for t in range(4, upto + 1):  # t-3 >= 1 para no usar el NaN inicial
        row = [d[t - 1], d[t - 2], d[t - 3]]
        for c in _GBR_FEATURES[3:]:
            row.append(df[c].values[t] if c in df.columns else 0.0)
        rows.append(row)
        targets.append(d[t])
    return np.array(rows), np.array(targets)


def fit_gbr(train):
    """GradientBoostingRegressor (scikit-learn): pocos datos, pocos árboles y poca
    profundidad. Semilla 42 para que sea reproducible."""
    X, y = _gbr_dataset(train, len(train) - 1)
    model = GradientBoostingRegressor(n_estimators=100, max_depth=2,
                                      random_state=SEED)
    model.fit(X, y)
    return model


def gbr_fitted(train, model):
    """Valores ajustados del GBR en entrenamiento (un paso adelante)."""
    X, _ = _gbr_dataset(train, len(train) - 1)
    g = train['gap_s'].values
    fitted = {t: g[t - 1] + pred for t, pred in zip(range(4, len(train)), model.predict(X))}
    return pd.Series(fitted)


def gbr_forecast(model, df, origin, h):
    """Pronóstico recursivo del GBR.

    ANTI-FUGA: dentro del horizonte, aero_dirty_lag1 y drs_lag1 se recalculan con
    el gap PRONOSTICADO (no con el real), porque dependen del gap de la vuelta
    anterior. delta_tyre_life se proyecta con drift 0 (sumando 0 por vuelta:
    ninguno de los dos pita dentro del tramo) y track_temp se mantiene.
    """
    g = df['gap_s'].values
    d = np.diff(g, prepend=np.nan)
    hist = [d[origin], d[origin - 1], d[origin - 2]]  # rezagos más recientes primero
    last_gap = g[origin]
    delta = df['delta_tyre_life'].values[origin]
    temp = df['track_temp'].values[origin] if 'track_temp' in df.columns else 0.0
    preds = []
    for _ in range(h):
        aero = 1.0 if abs(last_gap) < 1.5 else 0.0
        drs = 1.0 if abs(last_gap) < 1.0 else 0.0
        feat = np.array([[hist[0], hist[1], hist[2], aero, drs, delta, temp, 0.0]])
        d_pred = float(model.predict(feat)[0])
        gap_pred = last_gap + d_pred
        preds.append(gap_pred)
        hist = [d_pred, hist[0], hist[1]]
        last_gap = gap_pred  # el siguiente paso del horizonte usa el gap pronosticado
    return preds, [np.nan] * h, [np.nan] * h


# ------------------------------------------------------------------ ARIMAX con anti-fuga

def fit_arimax(train, order, trend, exog_cols):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        res = ARIMA(train['gap_s'], order=order, trend=trend,
                    exog=train[exog_cols]).fit()
    return res


def _arimax_exog_builder(df, origin, means, exog_cols):
    """Exógenas de cada paso del horizonte.

    ANTI-FUGA: aero_dirty_lag1 y drs_lag1 se recalculan con el gap pronosticado de
    la vuelta anterior (y con el real solo en el primer paso, que sí se conoce).
    delta_tyre_life se proyecta con drift 0 (cero paradas dentro del tramo),
    track_temp se mantiene y pit_dummy se pone en 0 (no se conocen paradas futuras).
    """
    def build(k):
        prev_gap = df['gap_s'].values[origin] if k == 0 else means[k - 1]
        row = []
        for c in exog_cols:
            if c == 'aero_dirty_lag1':
                row.append(1.0 if abs(prev_gap) < 1.5 else 0.0)
            elif c == 'drs_lag1':
                row.append(1.0 if abs(prev_gap) < 1.0 else 0.0)
            elif c == 'delta_tyre_life':
                row.append(df[c].values[origin])  # drift 0
            elif c == 'pit_dummy':
                row.append(0.0)
            else:
                row.append(df[c].values[origin])  # track_temp: se mantiene
        return row
    return build


def arimax_forecast(res, n_obs, h, df, origin, exog_cols):
    """Pronóstico del ARIMAX paso a paso, recalculando las exógenas en cada paso."""
    means, los, his = [], [], []
    rows = []
    builder = _arimax_exog_builder(df, origin, means, exog_cols)
    for k in range(h):
        rows.append(builder(k))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            pred = res.get_prediction(start=n_obs, end=n_obs + k,
                                      exog=np.array(rows))
        means.append(float(pred.predicted_mean.iloc[-1]))
        ci = pred.conf_int(alpha=ALFA).iloc[-1].values
        los.append(float(ci[0]))
        his.append(float(ci[1]))
    return means, los, his


def arima_forecast(res, n_obs, h):
    """Pronóstico del ARIMA (univariado) con intervalo de confianza al 95 %."""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        pred = res.get_prediction(start=n_obs, end=n_obs + h - 1)
    means = [float(v) for v in pred.predicted_mean]
    ci = pred.conf_int(alpha=ALFA)
    los = [float(v) for v in ci.iloc[:, 0]]
    his = [float(v) for v in ci.iloc[:, 1]]
    return means, los, his


# ------------------------------------------------------------------ walk-forward

def walk_forward(df, train_n, winner_order, winner_trend, exog_cols, h_list=(1, 5)):
    """Evaluación walk-forward con ventana creciente sobre el tramo de evaluación:
    en cada punto de corte se reentrena con todo lo anterior y se pronostican h
    vueltas. Devuelve {h: {modelo: DataFrame(lap, pred, lo, hi)}}."""
    n = len(df)
    y = df['gap_s'].values
    trend = 't' if winner_trend == 'con deriva' else \
            ('c' if winner_trend == 'con constante' else None)
    out = {h: {m: [] for m in MODELS} for h in h_list}

    for h in h_list:
        # corte desde el final del train hasta donde alcanza el horizonte h
        for origin in range(train_n - 1, n - h):
            train = df.iloc[:origin + 1]
            laps = [int(df['LapNumber'].values[origin + 1 + k]) for k in range(h)]

            # Naive
            m, lo, hi = naive_forecast(y[origin], h)
            for lap, v in zip(laps, m):
                out[h]['naive'].append((lap, v, np.nan, np.nan))

            # ARIMA (reentrenado en cada corte)
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                res_a = ARIMA(train['gap_s'], order=winner_order,
                              trend=trend).fit()
            m, lo, hi = arima_forecast(res_a, len(train), h)
            for lap, v, l_, h_ in zip(laps, m, lo, hi):
                out[h]['arima'].append((lap, v, l_, h_))

            # ARIMAX (reentrenado en cada corte)
            res_x = fit_arimax(train, winner_order, trend, exog_cols)
            m, lo, hi = arimax_forecast(res_x, len(train), h, df, origin, exog_cols)
            for lap, v, l_, h_ in zip(laps, m, lo, hi):
                out[h]['arimax'].append((lap, v, l_, h_))

            # GBR (reentrenado en cada corte)
            model = fit_gbr(train)
            m, lo, hi = gbr_forecast(model, df, origin, h)
            for lap, v in zip(laps, m):
                out[h]['gbr'].append((lap, v, np.nan, np.nan))

    frames = {}
    for h in h_list:
        frames[h] = {m: pd.DataFrame(rows, columns=['lap', 'pred', 'lo', 'hi'])
                     for m, rows in out[h].items()}
    return frames


# ------------------------------------------------------------------ métricas

def mase_scale(train):
    """Escala del MASE: MAE del naive un paso en entrenamiento (mean|diff|)."""
    return float(np.mean(np.abs(np.diff(train['gap_s'].values))))


def metrics_table(frames, eval_df, train):
    """MAE, RMSE y MASE por modelo y horizonte. No se usa MAPE porque el gap se
    acerca a 0 y al dividir por valores casi nulos la métrica explota."""
    scale = mase_scale(train)
    actual = eval_df.set_index('LapNumber')['gap_s']
    rows = []
    for h, by_model in frames.items():
        for name, f in by_model.items():
            # se puntúan TODOS los pronósticos del rollout de h vueltas (uno por
            # origen de corte × cada paso del horizonte)
            y_true = actual.reindex(f['lap'].values).values
            err = f['pred'].values - y_true
            mae = float(np.mean(np.abs(err)))
            rmse = float(np.sqrt(np.mean(err ** 2)))
            rows.append({'modelo': name, 'h': h, 'MAE': mae, 'RMSE': rmse,
                         'MASE': mae / scale})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ residuos

def train_residuals(name, train, winner_res=None, arimax_res=None, gbr_model=None):
    """Residuos de entrenamiento (un paso adelante) del modelo indicado."""
    g = train['gap_s'].values
    if name == 'naive':
        return np.diff(g)  # error un paso = la primera diferencia
    if name == 'arima':
        return np.asarray(winner_res.resid)
    if name == 'arimax':
        return np.asarray(arimax_res.resid)
    if name == 'gbr':
        fitted = gbr_fitted(train, gbr_model)
        idx = fitted.index.values
        return g[idx].values - fitted.values
    raise ValueError(name)


def residual_tests(resid, model_name):
    """Ljung-Box (rezagos 5 y 10) y Jarque-Bera sobre los residuos de entrenamiento."""
    resid = np.asarray(resid, dtype=float)
    lb = acorr_ljungbox(resid, lags=[5, 10], return_df=True)
    jb_stat, jb_p, skew, kurt = jarque_bera(resid)
    rows = []
    for lag in (5, 10):
        p = float(lb.loc[lag, 'lb_pvalue'])
        rows.append({'test': f'Ljung-Box (rezago {lag})', 'estadístico': float(lb.loc[lag, 'lb_stat']),
                     'p-value': p,
                     'conclusión': ('no se rechaza H0 → residuos sin autocorrelación (ruido blanco)'
                                    if p >= ALFA else 'se rechaza H0 → queda autocorrelación en los residuos')})
    rows.append({'test': 'Jarque-Bera (normalidad)', 'estadístico': float(jb_stat), 'p-value': float(jb_p),
                 'conclusión': ('no se rechaza H0 → residuos normales'
                                if jb_p >= ALFA else 'se rechaza H0 → residuos no normales')})
    return rows, {'skew': float(skew), 'kurt': float(kurt)}


# ------------------------------------------------------------------ figuras

def plot_fitted(train, fitted_arima, fitted_arimax, fitted_gbr, out_path=None):
    """fig4: serie real contra valores ajustados de ARIMA, ARIMAX y GBR en train."""
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(train['LapNumber'], train['gap_s'], color='black', lw=1.6, label='real')
    ax.plot(train['LapNumber'], fitted_arima.values, color='tab:blue', lw=1.2, ls='--', label='ARIMA (ajuste)')
    ax.plot(train['LapNumber'], fitted_arimax.values, color='tab:green', lw=1.2, ls='--', label='ARIMAX (ajuste)')
    ax.plot(train['LapNumber'], fitted_gbr.values, color='tab:red', lw=1.2, ls='--', label='GBR (ajuste 1 paso)')
    ax.set_title('Ajuste en muestra — serie real vs modelos (entrenamiento)')
    ax.set_xlabel('Vuelta')
    ax.set_ylabel('gap_s (segundos, positivo = VER detrás)')
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig4_ajuste_in_sample.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def plot_forecasts(eval_df, frames, out_path=None):
    """fig5: evaluación con real y pronósticos a h=1 y h=5 de los 4 modelos,
    IC 95 % para ARIMA y ARIMAX a h=5, líneas en 1,0 s y 1,5 s.

    ``frames`` es el dict devuelto por ``walk_forward``: {h: {modelo: df}}.
    h=1 se dibuja punteado con marcador cuadrado, h=5 punteado discontinuo
    con marcador circular."""
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(eval_df['LapNumber'], eval_df['gap_s'], color='black', lw=1.8, label='real')

    colors = {'naive': 'tab:gray', 'arima': 'tab:blue', 'arimax': 'tab:green', 'gbr': 'tab:red'}
    styles = {1: dict(ls=':', marker='s', ms=2.5, lw=1.0),
              5: dict(ls='--', marker='o', ms=3, lw=1.2)}
    for h in sorted(frames):
        for name in MODELS:
            f = frames[h][name].drop_duplicates(subset='lap', keep='first')
            ax.plot(f['lap'], f['pred'], color=colors[name], label=f'{name.upper()} (h={h})',
                    **styles.get(h, dict(ls='--', marker='o', ms=3, lw=1.2)))
            if h == 5 and f['lo'].notna().any():  # IC 95 % solo a h=5
                ax.fill_between(f['lap'], f['lo'], f['hi'], color=colors[name], alpha=0.12)

    ax.axhline(1.0, color='tab:blue', ls=':', lw=1, label='1,0 s (DRS)')
    ax.axhline(1.5, color='tab:red', ls=':', lw=1, label='1,5 s (aire sucio)')
    ax.set_title('Pronósticos a h = 1 y h = 5 — tramo de evaluación (IC 95 % ARIMA/ARIMAX a h = 5)')
    ax.set_xlabel('Vuelta')
    ax.set_ylabel('gap_s (segundos, positivo = VER detrás)')
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig5_pronosticos.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def plot_residuals(resid, winner_name, out_path=None):
    """fig6: grilla 2x2 del ganador — residuos en el tiempo, histograma con curva
    normal, Q-Q y ACF."""
    resid = np.asarray(resid, dtype=float)
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))

    axes[0, 0].plot(resid, color='steelblue', lw=1)
    axes[0, 0].axhline(0, color='black', lw=0.8)
    axes[0, 0].set_title('Residuos en el tiempo')

    axes[0, 1].hist(resid, bins=10, density=True, color='steelblue', alpha=0.7)
    xs = np.linspace(resid.min(), resid.max(), 100)
    axes[0, 1].plot(xs, scipy_stats.norm.pdf(xs, resid.mean(), resid.std()),
                    color='tab:orange', lw=1.5, label='normal')
    axes[0, 1].set_title('Histograma con curva normal')
    axes[0, 1].legend()

    qqplot(resid, line='s', ax=axes[1, 0])
    axes[1, 0].set_title('Q-Q plot')
    axes[1, 0].set_xlabel('Cuantiles teóricos')
    axes[1, 0].set_ylabel('Cuantiles muestrales')

    nlags = min(10, len(resid) // 2 - 1)
    vals = acf(resid, nlags=nlags, fft=True)
    axes[1, 1].bar(range(len(vals)), vals, color='steelblue', width=0.4)
    banda = 1.96 / np.sqrt(len(resid))
    axes[1, 1].axhline(banda, color='red', ls='--', lw=0.8)
    axes[1, 1].axhline(-banda, color='red', ls='--', lw=0.8)
    axes[1, 1].axhline(0, color='black', lw=0.8)
    axes[1, 1].set_title(f'ACF de residuos (nlags={nlags})')

    for ax in axes.ravel():
        ax.grid(alpha=0.3)
    fig.suptitle(f'Diagnóstico de residuos — modelo ganador: {winner_name}', y=1.00)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig6_residuos.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def plot_simulated(train, res_arima, res_arimax, exog_cols, out_path=None, n_reps=3):
    """fig7: series simuladas a partir de los modelos ajustados (consigna 2c).

    Cada trayectoria arranca en el estado inicial filtrado del modelo
    (``anchor='start'`` + ``initial_state``), o sea en el valor real de la
    primera vuelta, y avanza con los choques del propio modelo: son series que
    el modelo "podría" haber generado. Se usa un RNG sembrado con
    ``SEED`` en cada ``simulate`` para que la figura sea reproducible.

    En el ARIMAX las exógenas son las reales del entrenamiento: esta figura
    ilustra el modelo ajustado, no un pronóstico futuro (ahí sí rige el
    protocolo anti-fuga de ``_arimax_exog_builder``)."""
    x = train['LapNumber'].values
    y = train['gap_s'].values

    def _sim(res, exog=None):
        kw = dict(anchor='start', repetitions=n_reps,
                  rng=np.random.default_rng(SEED),
                  initial_state=np.asarray(res.filtered_state)[:, 0])
        if exog is not None:
            kw['exog'] = exog
        return np.asarray(res.simulate(len(train), **kw))

    sims = [('ARIMA', _sim(res_arima)),
            ('ARIMAX', _sim(res_arimax, train[exog_cols].values))]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharex=True, sharey=True)
    for ax, (name, s) in zip(axes, sims):
        ax.plot(x, y, color='black', lw=1.8, label='real')
        for j in range(s.shape[1]):
            ax.plot(x, s[:, j], lw=1.0, alpha=0.85, label=f'simulada {j + 1}')
        ax.set_title(f'{name} — series simuladas desde el inicio de la muestra')
        ax.set_xlabel('Vuelta')
        ax.grid(alpha=0.3)
    axes[0].set_ylabel('gap_s (segundos, positivo = VER detrás)')
    axes[0].legend(loc='best')
    fig.suptitle('Series simuladas con el modelo ajustado (3 trayectorias cada uno)', y=1.00)
    fig.tight_layout()
    path = Path(out_path) if out_path else FIG_DIR / 'fig7_simulados.png'
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


# ------------------------------------------------------------------ informe

def _fmt(v, n=4):
    return f'{v:.{n}f}' if isinstance(v, (float, np.floating)) else str(v)


def _md_table(rows, cols):
    head = '| ' + ' | '.join(cols) + ' |'
    sep = '|' + '|'.join(['---'] * len(cols)) + '|'
    body = ['| ' + ' | '.join(_fmt(r[c]) for c in cols) + ' |' for r in rows]
    return '\n'.join([head, sep] + body)


def write_model_results(cfg, note, grid, winner_order, winner_trend, mets,
                        arimax_rows, gbr_rows, resid_rows, winner_name,
                        research_para, out_path=None):
    """Escribe outputs/model_results.md con todo el resultado de la etapa."""
    p, d, q = winner_order
    tlabel = winner_trend
    equiv_naive = (p, d, q) == (0, 1, 0) and winner_trend == 'sin deriva'

    lines = [
        '# Modelos — Gap HAM vs VER, GP de Baréin 2021',
        '',
        '## Serie y división',
        '',
        f'- Serie principal: `{cfg["serie"]}` (desde eda_results.md), d = {d}',
        f'- {note}',
        f'- Orden ARIMA elegido: (p, d, q) = ({p}, {d}, {q}) — {tlabel}',
        '',
    ]
    if equiv_naive:
        lines += ['> Nota: el ganador (0,1,0) sin deriva equivale exactamente al naive '
                  '(paseo aleatorio), es decir, no mejora la línea base.', '']

    lines += [
        '## Métricas (walk-forward, ventana creciente)',
        '',
        _md_table(mets.to_dict('records'), ['modelo', 'h', 'MAE', 'RMSE', 'MASE']),
        '',
        'No se usa MAPE porque el gap se acerca a 0 en varias vueltas y la métrica explota.',
        '',
        '## Órdenes ARIMA evaluados (elegido por AIC)',
        '',
        _md_table(grid.to_dict('records'), ['p', 'd', 'q', 'tendencia', 'AIC', 'BIC']),
        '',
        '## Coeficientes del ARIMAX',
        '',
        _md_table(arimax_rows, ['variable', 'coeficiente', 'p-value']),
        '',
        '## Variables más importantes del GBR (top 5)',
        '',
        _md_table(gbr_rows, ['variable', 'importancia']),
        '',
        f'## Residuos del modelo ganador a h = 5: {winner_name}',
        '',
        _md_table(resid_rows, ['test', 'estadístico', 'p-value', 'conclusión']),
        '',
        '## Respuesta a la pregunta de investigación',
        '',
        research_para,
        '',
    ]
    path = Path(out_path) if out_path else OUTPUT_DIR / 'model_results.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path
