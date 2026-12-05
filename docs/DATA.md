# KAIST Rotating Machine Dataset Inventory & Schema

- **Source**: KAIST Vibration, Acoustic, Temperature, and Motor Current Dataset (`https://data.mendeley.com/datasets/ztmf3m7h5x`, CC BY 4.0, DOI `10.17632/ztmf3m7h5x.6`).
- **Location**: `data/raw/` (excluded from git via `.gitignore`).

## Raw File Counts & Formats
| Folder | Count | Format | Sampling Rate | Channels |
|---|---:|---|---|---|
| `data/raw/acoustic/` | 5 | `.mat` (LMS Test.Lab `Signal`) | 51,200 Hz | 1 (`values`, Pa), 60 s each (0 Nm only) |
| `data/raw/vibration/` | 45 | `.mat` (LMS Test.Lab `Signal`) | 25,600 Hz | 4 (`x_A`, `y_A`, `x_B`, `y_B`, g), 60–300 s |
| `data/raw/current_temp/` | 45 | `.tdms` (`Log` group) | ~25,608 Hz (`dt=3.905e-5 s`) | 5 (`Mod1/ai0,ai1` °C; `Mod2/ai0,ai2,ai3` A) |

## Experiments
- **Experiment A (`0Nm_4modal`)**: 0 Nm only, 3 classes (`Normal`, `BPFI`, `BPFO`), 4 modalities (`vibration`, `acoustic`, `temperature`, `current`). 5 recordings (`0Nm_Normal`, `0Nm_BPFI_03`, `0Nm_BPFI_10`, `0Nm_BPFO_03`, `0Nm_BPFO_10`), 60 s aligned each.
- **Experiment B (`multi_load_3modal`)**: 0, 2, 4 Nm, 5 classes (`Normal`, `BPFI`, `BPFO`, `Misalign`, `Unbalance`), 3 modalities (`vibration`, `temperature`, `current`), 45 recordings.

## Leakage Control
1. Contiguous time-block splitting (`train` -> gap -> `cal` -> gap -> `val` -> gap -> `test`) with `gap_windows >= 2` dropped at every boundary before any feature scaling or model fitting.
2. Leave-one-severity-out on Experiment A (`03` vs `10`).
3. Leave-one-load-out on Experiment B (`0`, `2`, `4` Nm).
4. Temperature-only baseline reported alongside full models to expose any recording-ID shortcut.
