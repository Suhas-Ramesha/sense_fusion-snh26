# Graph Report - sense_fusion-snh26  (2026-12-05)

## Corpus Check
- 82 files · ~32,245 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: (none) 1, .toml 1, .csv 1)

## Summary
- 551 nodes · 830 edges · 53 communities (32 shown, 21 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 23 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `098563d1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- verify.py
- acoustic
- Issue tracker: GitHub
- streamlit_app.py
- numpy
- gates
- Codebase Design
- During the session
- DataFrame
- with_server.py
- loaders.py
- Diagnosing Bugs
- Test-Driven Development
- SenseFusion: end-to-end build plan for Google Antigravity
- ModalityMaskedClassifier
- Process
- Web Application Testing
- Frontend Design
- SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)
- interface
- interface
- Domain Docs
- Issue tracker: Local Markdown
- Agent skills
- KAIST Rotating Machine Dataset Inventory & Schema
- SenseFusion — Third-Party Technology & AI Disclosure
- SenseFusion (SNH-AI-04)
- interface
- interface
- interface
- hitl-loop.template.sh
- interface
- interface
- SenseFusion Progress
- SenseFusion Architectural & Engineering Decisions
- reported_gates
- leakage-audit/SKILL.md
- DEMO_SCRIPT.md
- ROADMAP.md
- STATE.md
- sensefusion

## God Nodes (most connected - your core abstractions)
1. `simulate_recording()` - 24 edges
2. `main()` - 23 edges
3. `CrossModalReconstructor` - 23 edges
4. `extract_windows_dataframe()` - 20 edges
5. `SensorHealthMonitor` - 16 edges
6. `split_contiguous_blocks()` - 15 edges
7. `load_pipeline()` - 14 edges
8. `MeanBaseline` - 14 edges
9. `rank_repair_priority()` - 13 edges
10. `inject_sensor_fault()` - 13 edges

## Surprising Connections (you probably didn't know these)
- `Key Features` --references--> `SensorHealthMonitor`  [INFERRED]
  README.md → sensefusion/faults/health.py
- `25 Interview Questions & Answers` --references--> `build_trust_receipt()`  [INFERRED]
  docs/EXPLAIN_ME.md → sensefusion/decision/engine.py
- `SenseFusion — Honest Limitations` --references--> `LastValueBaseline`  [INFERRED]
  docs/LIMITATIONS.md → sensefusion/models/reconstructor.py
- `25 Interview Questions & Answers` --references--> `KNNBaseline`  [INFERRED]
  docs/EXPLAIN_ME.md → sensefusion/models/reconstructor.py
- `25 Interview Questions & Answers` --references--> `CrossModalReconstructor`  [INFERRED]
  docs/EXPLAIN_ME.md → sensefusion/models/reconstructor.py

## Import Cycles
- None detected.

## Communities (53 total, 21 thin omitted)

### Community 0 - "verify.py"
Cohesion: 0.06
Nodes (28): load_pipeline(), SenseFusion — Honest Limitations, Gate Summary, Reported Gates, SenseFusion Verification Results, main(), _run_playwright_qa(), _run_pytest_with_coverage() (+20 more)

### Community 1 - "acoustic"
Cohesion: 0.05
Nodes (38): classes, loads_nm, modalities, name, channels, modality, physical_range, sampling_rate_hz (+30 more)

### Community 2 - "Issue tracker: GitHub"
Cohesion: 0.06
Nodes (30): Before exploring, read these, Domain Docs, File structure, Flag ADR conflicts, Use the glossary's vocabulary, Conventions, Issue tracker: GitHub, Pull requests as a triage surface (+22 more)

### Community 3 - "streamlit_app.py"
Cohesion: 0.10
Nodes (12): _build_replay_chart(), _evaluate_window(), _load_css(), main(), advise_action(), build_trust_receipt(), rank_repair_priority(), RecoveryTracker (+4 more)

### Community 4 - "numpy"
Cohesion: 0.11
Nodes (11): extract_modality_features(), _spectral_stats(), SensorHealthMonitor, SensorHealthReport, inject_sensor_fault(), test_contiguous_zero_run_and_per_channel_drift_regressions(), test_hard_sensor_failure_detection_f1_above_090(), test_inject_all_fault_types_and_two_sensor_failure() (+3 more)

### Community 5 - "gates"
Cohesion: 0.07
Nodes (26): max_coverage, min_coverage, target_nominal, require_pass, gates, conformal_interval_coverage, fresh_clone, hard_sensor_failure_detection (+18 more)

### Community 6 - "Codebase Design"
Cohesion: 0.09
Nodes (21): 1. In-process, 2. Local-substitutable, 3. Remote but owned (Ports & Adapters), 4. True external (Mock), Deepening, Dependency categories, Seam discipline, Testing strategy: replace, don't layer (+13 more)

### Community 7 - "During the session"
Cohesion: 0.09
Nodes (20): ADR Format, Numbering, Optional sections, Template, What qualifies, When a decision changes, When to offer an ADR, GLOSSARY.md Format (+12 more)

### Community 8 - "DataFrame"
Cohesion: 0.12
Nodes (5): 25 Interview Questions & Answers, Module-by-Module Guide, SenseFusion — Plain-Language Architecture & 25 Interview Q&As, _feature_cols(), LastValueBaseline

### Community 10 - "loaders.py"
Cohesion: 0.17
Nodes (6): load_mat_signal(), load_recording_windows(), load_tdms_signals(), parse_condition_filename(), _slice_windows(), test_parse_condition_filename()

### Community 11 - "Diagnosing Bugs"
Cohesion: 0.13
Nodes (14): Completion criterion: a tight loop that goes red, Diagnosing Bugs, Minimise, Non-deterministic bugs, Phase 1: Build a feedback loop, Phase 2: Reproduce + minimise, Phase 3: Hypothesise, Phase 4: Instrument (+6 more)

### Community 12 - "Test-Driven Development"
Cohesion: 0.15
Nodes (10): Designing for Mockability, When to Mock, Anti-patterns, Rules of the loop, Seams: where tests go, Test-Driven Development, What a good test is, Bad Tests (+2 more)

### Community 13 - "SenseFusion: end-to-end build plan for Google Antigravity"
Cohesion: 0.17
Nodes (11): 10. Your timeline, 1. Why this challenge, and how it is judged, 2. Tool stack: one job per tool, 3. Setup (you, about 45 minutes), 4. Master prompt (paste into Antigravity), 5. Product specification, 6. Phases, 7. Gates (+3 more)

### Community 15 - "Process"
Cohesion: 0.25
Nodes (7): 1. Pin the fixed point, 2. Identify the spec source, 3. Identify the standards sources, 4. Spawn both sub-agents in parallel, 5. Aggregate, Process, Why two axes

### Community 16 - "Web Application Testing"
Cohesion: 0.25
Nodes (7): Best Practices, Common Pitfall, Decision Tree: Choosing Your Approach, Example: Using with_server.py, Reconnaissance-Then-Action Pattern, Reference Files, Web Application Testing

### Community 17 - "Frontend Design"
Cohesion: 0.29
Nodes (6): Design principles, Frontend Design, Ground your designs in the subject matter, More on writing in design, Process: plan, review against the brief, build, critique, Restraint and self-critique

### Community 18 - "SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)"
Cohesion: 0.29
Nodes (7): Architecture, Key Features, Launch Dashboard, Quick Start (Fresh Clone), Run Tests & Full Gate Verification, Screenshots, SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)

### Community 19 - "interface"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 20 - "interface"
Cohesion: 0.33
Nodes (5): interface, display_name, short_description, policy, allow_implicit_invocation

### Community 21 - "Domain Docs"
Cohesion: 0.33
Nodes (5): Before exploring, read these, Domain Docs, File structure, Flag ADR conflicts, Use the glossary's vocabulary

### Community 22 - "Issue tracker: Local Markdown"
Cohesion: 0.33
Nodes (5): Conventions, Issue tracker: Local Markdown, Wayfinding operations, When a skill says "fetch the relevant ticket", When a skill says "publish to the issue tracker"

### Community 23 - "Agent skills"
Cohesion: 0.40
Nodes (4): Agent skills, Domain docs, Issue tracker, SenseFusion — Agent Instructions

### Community 24 - "KAIST Rotating Machine Dataset Inventory & Schema"
Cohesion: 0.40
Nodes (4): Experiments, KAIST Rotating Machine Dataset Inventory & Schema, Leakage Control, Raw File Counts & Formats

### Community 25 - "SenseFusion — Third-Party Technology & AI Disclosure"
Cohesion: 0.40
Nodes (4): Dataset, Development & Agent Tooling Used, SenseFusion — Third-Party Technology & AI Disclosure, Software Libraries (CPU-Only, Open Source)

### Community 26 - "SenseFusion (SNH-AI-04)"
Cohesion: 0.40
Nodes (4): One-line summary, SenseFusion (SNH-AI-04), Source of Truth, Stack

### Community 28 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 29 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 30 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 31 - "hitl-loop.template.sh"
Cohesion: 0.83
Nodes (3): capture(), hitl-loop.template.sh script, step()

### Community 32 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 33 - "interface"
Cohesion: 0.50
Nodes (3): interface, display_name, short_description

### Community 34 - "SenseFusion Progress"
Cohesion: 0.50
Nodes (3): Phase 0–4: Core Pipeline, Phase 5: Production Streamlit Dashboard & Visual QA, SenseFusion Progress

## Knowledge Gaps
- **1 isolated node(s):** `sensefusion`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 323 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `CrossModalReconstructor` connect `verify.py` to `DataFrame`, `.fit`, `streamlit_app.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `CrossModalReconstructor` (e.g. with `25 Interview Questions & Answers` and `SenseFusion — Honest Limitations`) actually correct?**
  _`CrossModalReconstructor` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `sensefusion` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `verify.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05574229691876751 - nodes in this community are weakly interconnected._
- **Why does `SensorHealthMonitor` connect `numpy` to `verify.py`, `SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)`, `streamlit_app.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `acoustic` be split into smaller, more focused modules?**
  _Cohesion score 0.05128205128205128 - nodes in this community are weakly interconnected._
- **Why does `ModalityMaskedClassifier` connect `ModalityMaskedClassifier` to `verify.py`, `streamlit_app.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._