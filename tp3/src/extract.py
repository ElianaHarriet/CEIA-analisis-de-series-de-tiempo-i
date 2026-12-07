"""
extract.py — TP3: extracción de datos FastF1 y construcción del frame por vuelta.

UBA – LSE – Especialización en IA
Materia: Análisis de Series de Tiempo (Docente: Camilo Argoty)
Autor: Elina Harriet a2217

Solo extracción y limpieza: sin modelos ni gráficos.
La descarga usa caché local en tp3/cache_fastf1/ (nunca se abre a mano).
"""

from pathlib import Path

import fastf1
import pandas as pd

# Directorios del proyecto (relativos a tp3/)
BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / 'cache_fastf1'
DATA_DIR = BASE_DIR / 'data'
DATA_DIR.mkdir(exist_ok=True)


def load_race(year, gp):
    """Descarga la carrera con caché local: solo vueltas y clima, sin telemetría."""
    fastf1.Cache.enable_cache(str(CACHE_DIR))
    session = fastf1.get_session(year, gp, 'R')
    session.load(laps=True, telemetry=False, weather=True, messages=False)
    return session


def _pit_flag(sub):
    """1 si la vuelta tiene PitInTime o PitOutTime (entrada o salida de boxes)."""
    flag = pd.Series(False, index=sub.index)
    for col in ('PitInTime', 'PitOutTime'):
        if col in sub.columns:
            flag = flag | sub[col].notna()
    return flag.astype(int)


def build_lap_frame(session, leader, chaser):
    """Frame una fila por vuelta: gap, gomas, clima, marcas de pit y de neutralización."""
    laps = session.laps
    cols = ['LapNumber', 'Time', 'Compound', 'TyreLife',
            'PitInTime', 'PitOutTime', 'TrackStatus']

    l_leader = laps[laps['Driver'] == leader][cols].set_index('LapNumber').sort_index()
    l_chaser = laps[laps['Driver'] == chaser][cols].set_index('LapNumber').sort_index()

    # --- gap_s: momento en que el chaser cruza la meta menos el del leader (segundos)
    gap = (l_chaser['Time'] - l_leader['Time']).dt.total_seconds()

    # --- track_temp: temperatura de pista del clima al momento del cruce de meta
    weather = session.weather_data[['Time', 'TrackTemp']].sort_values('Time')
    leader_times = l_leader.reset_index()[['LapNumber', 'Time']].sort_values('Time')
    wt = pd.merge_asof(leader_times, weather, on='Time', direction='backward')
    track_temp = wt.set_index('LapNumber')['TrackTemp']

    df = pd.DataFrame({
        'gap_s': gap,
        # positivo = el perseguidor tiene gomas más nuevas
        'delta_tyre_life': l_leader['TyreLife'] - l_chaser['TyreLife'],
        'compound_leader': l_leader['Compound'],
        'compound_chaser': l_chaser['Compound'],
        'track_temp': track_temp,
        'pit_leader': _pit_flag(l_leader),
        'pit_chaser': _pit_flag(l_chaser),
        # TrackStatus distinto de '1' = neutralización (SC, amarilla, VSC, bandera roja)
        'status_code': l_leader['TrackStatus'].astype(str),
    }).sort_index()
    df['neutralizacion'] = (df['status_code'] != '1').astype(int)

    # --- lag1: aire sucio y DRS según el |gap| de la vuelta anterior
    prev_gap = df['gap_s'].abs().shift(1)
    df['aero_dirty_lag1'] = prev_gap.lt(1.5).astype(float).where(prev_gap.notna())
    df['drs_lag1'] = prev_gap.lt(1.0).astype(float).where(prev_gap.notna())

    df.index.name = 'LapNumber'
    return df.reset_index()


def save_full(df):
    """Guarda data/full_race.csv con todas las vueltas y todas las marcas."""
    path = DATA_DIR / 'full_race.csv'
    df.to_csv(path, index=False)
    return path
