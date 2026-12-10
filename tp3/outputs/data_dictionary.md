# Diccionario de datos: TP3 GP de Baréin 2021 (HAM vs VER)
Autor: Eliana Harriet (a2217)

Fuentes: FastF1 (`session.laps` y `session.weather_data`) y cálculos propios.
Archivos: `data/full_race.csv` (todas las vueltas), `data/clean_stint.csv`, `data/race_green.csv`.

| nombre | tipo | unidad | origen | descripción |
|---|---|---|---|---|
| `LapNumber` | int | vuelta | FastF1 laps | Número de vuelta. |
| `gap_s` | float | segundos | cálculo (Time chaser − leader) | Momento en que el CHASER cruza la meta menos el del LEADER. Positivo = chaser detrás. |
| `delta_tyre_life` | float | vueltas de goma | cálculo (TyreLife leader − chaser) | Vida de goma del LEADER menos la del CHASER. Positivo = el perseguidor tiene gomas más nuevas. |
| `compound_leader` | cat | n/a | FastF1 Compound | Compuesto del LEADER en la vuelta. |
| `compound_chaser` | cat | n/a | FastF1 Compound | Compuesto del CHASER en la vuelta. |
| `track_temp` | float | °C | FastF1 weather (merge_asof por Time) | Temperatura de pita al cruce de meta de la vuelta. |
| `pit_leader` | 0/1 | n/a | FastF1 PitInTime/PitOutTime | 1 si el LEADER entró o salió de boxes en la vuelta. |
| `pit_chaser` | 0/1 | n/a | FastF1 PitInTime/PitOutTime | 1 si el CHASER entró o salió de boxes en la vuelta. |
| `status_code` | str | código | FastF1 TrackStatus | Código de pista de la vuelta (1=verde, 2=amarilla, 4=SC, 5=roja, 6=VSC). |
| `neutralizacion` | 0/1 | n/a | cálculo (status_code != 1) | 1 si hubo neutralización en la vuelta. |
| `aero_dirty_lag1` | float | 0/1 | cálculo (|gap| de la vuelta anterior < 1.5) | 1 si el aire sucio afectó al perseguidor en la vuelta anterior. NaN en la vuelta 1. |
| `drs_lag1` | float | 0/1 | cálculo (|gap| de la vuelta anterior < 1.0) | 1 si el perseguidor estaba en rango de DRS en la vuelta anterior. NaN en la vuelta 1. |
| `overtake_flag` | 0/1 | n/a | cálculo (cambio de signo de gap_s) | Solo en clean_stint: 1 si el gap cambió de signo en la vuelta. |
| `pit_dummy` | 0/1 | n/a | cálculo (pit_leader o pit_chaser) | Solo en race_green: 1 en la vuelta de pit de cualquiera de los dos. |
