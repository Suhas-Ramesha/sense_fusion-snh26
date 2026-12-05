# SenseFusion Progress

## Phase 0: Setup & GSD Initialization
- [x] Tooling, skills, `requirements.txt`, `config/`, `.agents/`, `.planning/` committed (`25ab566`)

## Phase 1: Data, Features, Splits & Simulator
- [x] KAIST dataset inventoried in `docs/DATA.md`
- [x] `sensefusion/data/loaders.py` (`.mat` + `.tdms` 1s aligned windowing)
- [x] `sensefusion/data/features.py` (22 physical features across 4 modalities)
- [x] `sensefusion/data/splits.py` (contiguous block splits with guard gaps + leave-one-severity/load-out)
- [x] `sensefusion/data/simulator.py` (seeded synthetic generator matching KAIST schema)
- [x] `tests/test_data.py` (6/6 passing, including real KAIST smoke test)
