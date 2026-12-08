"""
clean.py — TP3: series limpias, diccionario de datos y resumen de consola.

UBA – LSE – Especialización en IA
Materia: Análisis de Series de Tiempo (Docente: Camilo Argoty)
Autor: Elina Harriet a2217

Las dos series limpias se detectan a partir de los datos (no se asumen):
  - clean_stint : tramo final de persecución (después de la última parada,
                  bandera verde, sin pits, vueltas consecutivas).
  - race_green  : carrera en pista verde: después del Safety Car inicial y
                  sin vueltas con neutralización posteriores (amarilla/SC);
                  las vueltas de pit se marcan con pit_dummy, no se borran.
"""

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'outputs'
OUTPUT_DIR.mkdir(exist_ok=True)


# ------------------------------------------------------------------ series limpias

def detect_clean_stint(df):
    """Tramo final de persecución. Devuelve (DataFrame, conteo de exclusiones)."""
    # 1) última parada de cualquiera de los dos (detectada de los datos)
    pit_laps = df.loc[(df['pit_leader'] == 1) | (df['pit_chaser'] == 1), 'LapNumber']
    start = int(pit_laps.max()) + 1 if len(pit_laps) else int(df['LapNumber'].min())

    cand = df[df['LapNumber'] >= start]
    excluded = {'neutralizacion': 0, 'pit': 0, 'no_consecutiva': 0}

    # 2) filtrar en orden: bandera verde, sin vueltas de pit
    valid_laps = []
    for _, row in cand.iterrows():
        if row['neutralizacion'] == 1:
            excluded['neutralizacion'] += 1
        elif row['pit_leader'] == 1 or row['pit_chaser'] == 1:
            excluded['pit'] += 1
        else:
            valid_laps.append(int(row['LapNumber']))

    # 3) última corrida de vueltas consecutivas (va hasta el final)
    run, expected = [], None
    for lap in reversed(valid_laps):
        if expected is None:
            expected = lap
        if lap == expected:
            run.append(lap)
            expected -= 1
        else:
            break
    run = sorted(run)
    excluded['no_consecutiva'] = len(valid_laps) - len(run)

    stint = df[df['LapNumber'].isin(run)].copy().reset_index(drop=True)

    # 4) marcar cambios de signo del gap: NO se corta el tramo
    g = stint['gap_s']
    prev = g.shift(1)
    stint['overtake_flag'] = (((g > 0) & (prev < 0)) | ((g < 0) & (prev > 0))).astype(int)

    return stint, {'start_lap': start, **excluded}


def detect_race_green(df):
    """Carrera en pista verde: tras el SC inicial y sin neutralizaciones
    posteriores (TrackStatus ≠ 1). Devuelve (DataFrame, exclusiones)."""
    neutral_laps = set(df.loc[df['neutralizacion'] == 1, 'LapNumber'])
    sc_laps = df.loc[df['status_code'].str.contains('4', na=False), 'LapNumber']

    start = int(df['LapNumber'].min())
    excluded = 0
    if len(sc_laps):
        # bloque neutral contiguo que contiene el primer Safety Car
        first_sc = int(sc_laps.min())
        block_start = first_sc
        while (block_start - 1) in neutral_laps:
            block_start -= 1
        block_end = block_start
        while (block_end + 1) in neutral_laps:
            block_end += 1
        start = block_end + 1
        excluded = start - int(df['LapNumber'].min())

    # además del bloque inicial del SC, se excluyen las vueltas con
    # neutralización posteriores (bandera amarilla / SC): TrackStatus ≠ 1
    in_range = df['LapNumber'] >= start
    neutral_post = int((in_range & (df['neutralizacion'] == 1)).sum())
    green = df[in_range & (df['neutralizacion'] == 0)].copy()
    # en vez de borrar las vueltas de pit, se marcan con pit_dummy
    green['pit_dummy'] = ((green['pit_leader'] == 1) | (green['pit_chaser'] == 1)).astype(int)
    return green.reset_index(drop=True), {'start_lap': start, 'excluded': excluded,
                                          'neutral_post': neutral_post}


def save_series(stint, green):
    p1 = DATA_DIR / 'clean_stint.csv'
    p2 = DATA_DIR / 'race_green.csv'
    stint.to_csv(p1, index=False)
    green.to_csv(p2, index=False)
    return p1, p2


# ---------------------------------------------------------- diccionario de datos

_ROWS = [
    ('LapNumber', 'int', 'vuelta', 'FastF1 laps', 'Número de vuelta.'),
    ('gap_s', 'float', 'segundos', 'cálculo (Time chaser − leader)',
     'Momento en que el CHASER cruza la meta menos el del LEADER. Positivo = chaser detrás.'),
    ('delta_tyre_life', 'float', 'vueltas de goma', 'cálculo (TyreLife leader − chaser)',
     'Vida de goma del LEADER menos la del CHASER. Positivo = el perseguidor tiene gomas más nuevas.'),
    ('compound_leader', 'cat', '—', 'FastF1 Compound', 'Compuesto del LEADER en la vuelta.'),
    ('compound_chaser', 'cat', '—', 'FastF1 Compound', 'Compuesto del CHASER en la vuelta.'),
    ('track_temp', 'float', '°C', 'FastF1 weather (merge_asof por Time)',
     'Temperatura de pita al cruce de meta de la vuelta.'),
    ('pit_leader', '0/1', '—', 'FastF1 PitInTime/PitOutTime', '1 si el LEADER entró o salió de boxes en la vuelta.'),
    ('pit_chaser', '0/1', '—', 'FastF1 PitInTime/PitOutTime', '1 si el CHASER entró o salió de boxes en la vuelta.'),
    ('status_code', 'str', 'código', 'FastF1 TrackStatus',
     'Código de pista de la vuelta (1=verde, 2=amarilla, 4=SC, 5=roja, 6=VSC).'),
    ('neutralizacion', '0/1', '—', 'cálculo (status_code != 1)', '1 si hubo neutralización en la vuelta.'),
    ('aero_dirty_lag1', 'float', '0/1', 'cálculo (|gap| de la vuelta anterior < 1.5)',
     '1 si el aire sucio afectó al perseguidor en la vuelta anterior. NaN en la vuelta 1.'),
    ('drs_lag1', 'float', '0/1', 'cálculo (|gap| de la vuelta anterior < 1.0)',
     '1 si el perseguidor estaba en rango de DRS en la vuelta anterior. NaN en la vuelta 1.'),
    ('overtake_flag', '0/1', '—', 'cálculo (cambio de signo de gap_s)',
     'Solo en clean_stint: 1 si el gap cambió de signo en la vuelta.'),
    ('pit_dummy', '0/1', '—', 'cálculo (pit_leader o pit_chaser)',
     'Solo en race_green: 1 en la vuelta de pit de cualquiera de los dos.'),
]


def write_data_dictionary():
    """Escribe outputs/data_dictionary.md con la tabla de columnas."""
    path = OUTPUT_DIR / 'data_dictionary.md'
    lines = [
        '# Diccionario de datos — TP3 GP de Baréin 2021 (HAM vs VER)',
        '',
        'Fuentes: FastF1 (`session.laps` y `session.weather_data`) y cálculos propios.',
        'Archivos: `data/full_race.csv` (todas las vueltas), `data/clean_stint.csv`, `data/race_green.csv`.',
        '',
        '| nombre | tipo | unidad | origen | descripción |',
        '|---|---|---|---|---|',
    ]
    for name, typ, unit, origin, desc in _ROWS:
        lines.append(f'| `{name}` | {typ} | {unit} | {origin} | {desc} |')
    lines.append('')
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path


# --------------------------------------------------------------- resumen consola

def _pit_events(df, driver_col, compound_col):
    """Vueltas en que paró un piloto, agrupadas en corridas, con compuesto antes → después."""
    pit_laps = df.loc[df[driver_col] == 1, 'LapNumber'].tolist()
    if not pit_laps:
        return []
    comp = df.set_index('LapNumber')[compound_col]
    runs, cur = [], [pit_laps[0]]
    for lap in pit_laps[1:]:
        if lap == cur[-1] + 1:
            cur.append(lap)
        else:
            runs.append(cur)
            cur = [lap]
    runs.append(cur)

    events = []
    for run in runs:
        a, b = run[0], run[-1]
        c_a, c_b = comp.get(a), comp.get(b)
        if a != b:                      # corrida [entrada, salida]: old → new
            antes, desp = c_a, c_b
        else:                           # vuelta única: decidir por cambio de compuesto
            prev = comp.get(a - 1)
            if prev is not None and prev != c_b:
                antes, desp = prev, c_b           # era la vuelta de salida
            else:
                nxt = comp.get(a + 1)
                antes, desp = c_b, (nxt if nxt is not None else c_b)
        events.append((a, b, antes, desp))
    return events


def print_summary(df, stint, green, stint_info, green_info, title=''):
    total = len(df)
    print('=' * 62)
    print(f'RESUMEN TP3 — {title}')
    print('=' * 62)
    print(f'Vueltas totales (full_race): {total} '
          f'(vuelta {int(df.LapNumber.min())} → {int(df.LapNumber.max())})')

    print('\nSeries limpias:')
    print(f'  clean_stint: {len(stint)} vueltas '
          f'(vuelta {int(stint.LapNumber.min())} → {int(stint.LapNumber.max())})'
          f'  [arranca tras última parada, vuelta {stint_info["start_lap"]}]')
    print(f'  race_green : {len(green)} vueltas '
          f'(vuelta {int(green.LapNumber.min())} → {int(green.LapNumber.max())})'
          f'  [arranca en vuelta {green_info["start_lap"]}]')

    print('\nVueltas en que paró cada piloto (compuesto antes → después):')
    for name, pit_col, comp_col in (('LEADER', 'pit_leader', 'compound_leader'),
                                    ('CHASER', 'pit_chaser', 'compound_chaser')):
        events = _pit_events(df, pit_col, comp_col)
        if not events:
            print(f'  {name}: no paró')
        for a, b, antes, desp in events:
            lap_txt = f'vuelta {a}' if a == b else f'vueltas {a}-{b}'
            print(f'  {name}: {lap_txt} ({antes} → {desp})')

    print('\nVueltas con neutralización y su código:')
    neut = df[df['neutralizacion'] == 1]
    if neut.empty:
        print('  ninguna')
    else:
        for _, row in neut.iterrows():
            print(f'  vuelta {int(row.LapNumber)}: código {row.status_code}')

    print('\nVueltas excluidas y motivo:')
    print(f'  clean_stint (rango posterior a la vuelta {stint_info["start_lap"]}): '
          f'neutralización={stint_info["neutralizacion"]}, '
          f'pit={stint_info["pit"]}, '
          f'no consecutiva={stint_info["no_consecutiva"]}')
    print(f'  race_green: neutralización inicial (SC)={green_info["excluded"]}, '
          f'neutralización posterior={green_info["neutral_post"]}')

    print('\nValores nulos:')
    any_null = False
    for name, frame in (('full_race', df), ('clean_stint', stint), ('race_green', green)):
        n = int(frame.isna().sum().sum())
        if n:
            any_null = True
            cols = {c: int(v) for c, v in frame.isna().sum().items() if v}
            print(f'  {name}: {n}  {cols}')
    if not any_null:
        print('  ninguno')

    print('\nTramo de persecución (clean_stint):')
    g0, g1 = stint['gap_s'].iloc[0], stint['gap_s'].iloc[-1]
    print(f'  gap inicial: {g0:+.3f} s | gap final: {g1:+.3f} s')
    print(f'  vueltas con |gap| < 1 s: {int((stint["gap_s"].abs() < 1).sum())}')
    print(f'  vueltas con cambio de signo (overtake_flag): {int(stint["overtake_flag"].sum())}')

    print('\nRangos (full_race):')
    d = df['delta_tyre_life']
    t = df['track_temp']
    print(f'  delta_tyre_life: {d.min():+.0f} … {d.max():+.0f} vueltas de goma')
    print(f'  track_temp: {t.min():.1f} … {t.max():.1f} °C')
    print('=' * 62)
