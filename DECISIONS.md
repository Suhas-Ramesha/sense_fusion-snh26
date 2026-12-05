# SenseFusion Architectural & Engineering Decisions

## 2026-12-05
- **Python & Playwright**: Installed Python 3.11.18 via `uv` into `.venv/`. Pinned `playwright==1.49.1` because macOS 13.2 `arm64` is unsupported by Playwright 1.65+ (`mac13-arm64` dropped).
- **Issue Tracker**: Local markdown under `.scratch/<feature>/` (`docs/agents/issue-tracker.md`) since `gh` CLI is not installed and the build is self-contained.
- **GSD Initialization**: Initialized `.planning/` directly from the approved `BUILD_PLAN.md` specification rather than running interactive discovery, per the autonomy mandate.
- **Data Layout**: Unpacked KAIST dataset into `data/raw/{acoustic,current_temp,vibration}/` and excluded `data/raw/` from git in `.gitignore`.
