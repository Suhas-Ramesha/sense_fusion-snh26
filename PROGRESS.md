# SenseFusion Progress

## Phase 0: Setup & GSD Initialization
- [x] Tooling, skills, `requirements.txt`, `config/`, `.agents/`, `.planning/` committed (`25ab566`)

## Phase 1: Data, Features, Splits & Simulator
- [x] `sensefusion/data/` (`loaders.py`, `features.py`, `splits.py`, `simulator.py`) & `tests/test_data.py` committed (`1b0c59c`)

## Phase 2: Faults & Health
- [x] `sensefusion/faults/` (`injector.py`, `health.py`) & `tests/test_faults.py` committed (`a1fa883`)

## Phase 3: Reconstruction, Conformal Intervals & Abstention
- [x] `sensefusion/models/reconstructor.py` (Mean, LastValue, KNN baselines + GBR quantile reconstructor + split CQR calibration)
- [x] `sensefusion/models/abstention.py` (`AbstentionPolicy` calibrated on `cal`)
- [x] `tests/test_reconstruction.py` (3/3 passing)
