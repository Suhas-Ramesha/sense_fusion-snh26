# SenseFusion Progress

## Phase 0: Setup & GSD Initialization
- [x] Tooling, skills, `requirements.txt`, `config/`, `.agents/`, `.planning/` committed (`25ab566`)

## Phase 1: Data, Features, Splits & Simulator
- [x] `sensefusion/data/` (`loaders.py`, `features.py`, `splits.py`, `simulator.py`) & `tests/test_data.py` committed (`1b0c59c`)

## Phase 2: Faults & Health
- [x] `sensefusion/faults/injector.py` (6 fault types + two-sensor outages)
- [x] `sensefusion/faults/health.py` (`SensorHealthMonitor` + reliability score)
- [x] `tests/test_faults.py` (4/4 passing, F1 >= 0.90, machine fault vs sensor fault verified)
