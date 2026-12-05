# SenseFusion: end-to-end build plan for Google Antigravity

SpectoV SNH'26 | AI track | SNH-AI-04 | Submit by **Sunday 6 December 2026** (the rules page gives no time of day)

## 1. Why this challenge, and how it is judged

SenseFusion can be shown in seconds (kill a sensor, watch the system respond), can be measured honestly, and runs free on a CPU. In a quick public GitHub search it also looked less crowded than CausalTwin, NeuroRoute and MemoryMesh; that is a limited sample. One public SenseFusion entry (Pramana: webcam, microphone, phone) is already detailed, so this build takes an industrial angle with a published dataset. No plan can guarantee a top 10 place.

| Official criterion | Weight | What earns it here |
|---|---|---|
| Technical implementation | 25% | Cross-modal reconstruction, conformal intervals, leakage-safe tests |
| Innovation and originality | 20% | Repair priority, abstention, probation for returning sensors |
| Problem solving and impact | 20% | Safe action advice for a maintenance engineer |
| User experience | 15% | One clear screen, judge "Break it" mode |
| Scalability and feasibility | 10% | Sensor config file, CSV replay, CPU only, latency measured |
| Presentation and demonstration | 10% | Fixed 90 second story, video, live link |

The rules allow generative AI tools, require disclosure of significant third-party technology, require you to explain your own implementation, and disqualify fabricated results. Entry is individual.

## 2. Tool stack: one job per tool

Running several orchestrators at once makes agents overwrite each other and burns quota. Each tool below has one job.

| Tool | Its one job | Tier |
|---|---|---|
| GSD Core (open-gsd/gsd-core) | The only planner: phases and project state | Core |
| Antigravity /goal | Keeps the agent working until gates have evidence | Core |
| Antigravity subagents | Multi-agent work, isolated git worktrees | Core |
| Matt Pocock skills | TDD, debugging, design, code review habits | Core |
| anthropics/skills (frontend-design) | UI taste, layout, typography, colour, spacing | Core |
| anthropics/skills (webapp-testing) | Playwright end-to-end tests of the live UI | Core |
| Beautiful.ai (beautiful-ai skill) | Slide/visual reference for production-level polish; install via `npx skills add beautiful-ai/skills -a antigravity -y` if the registry lists it, otherwise use as a design reference | Core |
| CodeRabbit | Independent review before each merge | Core |
| agentmemory | The only shared memory between sessions and agents | Helpful |
| Graphify | Code map for review and your interview prep | Helpful |
| Ralph loop (script in section 8) | Fix loop in the terminal if /goal stalls | Fallback |
| REA (morluto/rea) | Outside-in check of YOUR deployed site only | Optional |
| Ruflo (ruvnet/ruflo) | Extra multi-agent MCP; Antigravity setup is not documented | Optional |
| Roo Code | Do not use: extension shut down 15 May 2026. Zoo Code, Cline or Kilo Code are alternative editors; none is needed | Skipped |

Rules: if a tool is not working after 15 minutes, skip it and note that in DECISIONS.md. Superpowers (in the earlier plan) is dropped because GSD and the Pocock skills cover it. Do not add MCP Agent Mail: its Python version is deprecated and agentmemory plus git already cover this.

## 3. Setup (you, about 45 minutes)

Needs Node.js, Python 3.11, git, uv (or pipx) and Antigravity. These tools run code on your machine: install only in this project, read what each setup changes, and back up `~/.gemini/config/mcp_config.json` first. Commands come from each project's documentation; they were not test-run for you.

Create a public GitHub repo `sensefusion-snh26`, clone it, put this file in the root as `BUILD_PLAN.md`, then:

```bash
# Core
npx @opengsd/gsd-core@latest --antigravity --global
npx skills@latest add mattpocock/skills -a antigravity
#   pick: setup-matt-pocock-skills, tdd, diagnosing-bugs, codebase-design,
#         domain-modeling, code-review, handoff
npx skills add anthropics/skills --skill webapp-testing --skill frontend-design -a antigravity -y
# Check if beautiful-ai skill is in the registry; install if listed
npx skills search beautiful-ai -a antigravity
npx skills add beautiful-ai/skills -a antigravity -y   # skip if not found
pip install playwright
playwright install chromium

# CodeRabbit CLI, Windows PowerShell
irm https://cli.coderabbit.ai/install.ps1 | iex
# macOS or Linux instead: curl -fsSL https://cli.coderabbit.ai/install.sh | sh
coderabbit auth login
agy plugin install coderabbit      # in the app: install it from Customizations

# Helpful
npm install -g @agentmemory/agentmemory@latest
agentmemory                        # leave running in its own terminal
agentmemory connect antigravity --with-hooks    # for agy: antigravity-cli
uv tool install graphifyy
graphify antigravity install

# Optional, only after the core build works
npx rea-agents setup
```

Optional Ruflo: merge this into the existing `mcpServers` object, never replace the file.

```json
"ruflo": { "command": "npx", "args": ["-y", "ruflo@latest", "mcp", "start"] }
```

Open the folder in Antigravity and ask: "List your available skills." Run `/setup-matt-pocock-skills` once.

Then run `/frontend-design` and read its output before writing a single line of UI code. This sets the visual language for the whole project.

CodeRabbit advertises free reviews for open-source projects; check the terms and your allowance with `coderabbit usage`. Never approve paid credits. Target spend: ₹0.

Download the data now: https://data.mendeley.com/datasets/ztmf3m7h5x (CC BY 4.0) into `data/raw/`.

## 4. Master prompt (paste into Antigravity)

```text
/goal Build SenseFusion exactly as specified in BUILD_PLAN.md until every gate in
section 7 has evidence and scripts/verify.py passes twice in a row, or is recorded
as an honest limitation under the stop rules.

Start: read BUILD_PLAN.md fully. Initialise GSD from it (gsd-new-project with
--auto @BUILD_PLAN.md), then run the phases (gsd-autonomous). Find the exact
command spelling in your installed skills list. If GSD is unavailable, follow
section 6 directly.

Autonomy: the design is approved. Do not ask me questions. Choose the simplest
option and log it in DECISIONS.md. Stop only for a login, credential, payment,
data deletion, or a push that rewrites history.

UI/UX mandate: this must look like a production SaaS product, not a hackathon
prototype or an AI-generated template. Before writing any UI code, run
/frontend-design and read its full output. Then apply these non-negotiable rules:
- Use a single cohesive design system: one font pair (e.g. Inter + JetBrains Mono),
  a 4 or 8 px spacing grid, and a maximum of 3 accent colours with clear hierarchy.
- No default Streamlit theme. Override with custom CSS in app/style.css loaded via
  st.markdown. Dark background (#0F1117 or similar), light text, subtle card borders.
- Every component must have intentional whitespace. No crowded layouts.
- Charts use Plotly with a custom template matching the app palette. No default grey.
- Sensor cards use colour only for status (green=healthy, amber=degraded,
  red=failed) — never decorative colour.
- Typography: headings are bold and sized, body text is 14–15 px, monospace for
  raw values and IDs only.
- Observed values: solid line/filled. Inferred values: dashed line + shaded band.
  UNAVAILABLE: greyed out with a clear label. This must be legible without a legend.
- The Break-it panel must look like a physical control board — toggle switches,
  not checkboxes.
- Trust receipt and Proof tab must feel like a data room, not a debug dump.
- Run the webapp-testing skill after every dashboard change and fix all visual
  regressions before the next commit.
- Do a final visual QA pass: screenshot every page at 1440 × 900, check for
  alignment, contrast (WCAG AA minimum), and anything that looks auto-generated
  (gradient soup, random card shadows, mismatched radii). Fix before marking
  phase 5 complete.

Per phase: plan, write failing tests (tdd skill), implement, run tests, fix with
diagnosing-bugs, review with code-review, then `coderabbit review --agent
--uncommitted` before committing (if rate limited, note it and continue), update
PROGRESS.md, commit.

Multi-agent: you are the only lead. Define subagents in .agents/agents/ after
checking the exact tool names in the Antigravity docs. Run at most 2 builders in
parallel, each in a `branch` workspace, with separate folders. Merge one at a
time and run all tests after each merge. Reviewer agents do not edit code.

Honesty: never fake, hard-code or hand-edit a result. Never weaken a test or
change gates.yaml to pass. Report true numbers. Do not tune on test data.

Stop rules: 3 serious attempts per failing gate, then write the true value in
docs/LIMITATIONS.md, mark that gate "reported" and continue.
```

Subagent roles: `data-engineer` (data, features), `ml-engineer` (reconstruction, uncertainty, classifier), `ui-engineer` (dashboard), `leakage-auditor` (read only), `judge` (read only: scores the project against section 1 and lists the 5 biggest weaknesses).

## 5. Product specification

**One line:** when a machine sensor fails, SenseFusion estimates what it would have shown, says how unsure it is, and never presents a guess as a measurement.

**Features**

1. Every value tagged `OBSERVED`, `INFERRED` or `UNAVAILABLE`.
2. Sensor health monitor and reliability score per sensor.
3. Cross-modal reconstruction of features (not raw waveforms) with 90% conformal intervals.
4. Abstention when the remaining sensors cannot support an answer.
5. Safe action advice: Continue, Inspect, or Stop and check, with the reason. Simple written rules, labelled as advice.
6. Repair priority: ranks failed sensors by how much restoring each would cut uncertainty, estimated on calibration data.
7. Recovery: a returning sensor is on probation for N consistent windows.
8. Break it mode: the judge disables or corrupts any sensor live.
9. Trust receipt: downloadable JSON of what was observed, inferred, how sure, and why.
10. Proof tab: baselines, interval coverage, and the cases where reconstruction does not help.

**Stack:** Python 3.11, NumPy, SciPy, pandas, scikit-learn, nptdms, Streamlit, Plotly, pytest, Playwright. No LLM, no paid API, no GPU.

**Data (important).** KAIST rotating machine dataset. Per its Data in Brief article, acoustic recordings exist only at 0 Nm for normal and inner/outer race faults (0.3 and 1.0 mm). So run two experiments and never invent the missing audio:

- A, four modalities (vibration, acoustic, temperature, current): 0 Nm, 3 classes. Main live demo.
- B, three modalities (vibration, temperature, current): 0, 2, 4 Nm, 5 classes including misalignment and unbalance.

Sampling: 25.6 kHz, acoustic 51.2 kHz. Align on 1 s windows.

**Leakage control.** Split contiguous time blocks with gaps before fitting anything; overlap windows only inside a split. Add leave-one-load-out (B) and leave-one-severity-out (A). Each condition has very few recordings, and temperature may identify a recording: test temperature alone and report it.

**Fallback.** Build a seeded simulator with the same schema for tests. If real data is unusable by Saturday 11 AM, use it and label every screen and document SIMULATED.

**Architecture**
```
data/simulator -> 1 s windows -> features -> fault injector -> health monitor
-> reliability -> reconstructor -> conformal intervals -> classifier + abstain
-> advice + repair priority -> recovery -> provenance log -> dashboard
```
Layout: `sensefusion/`, `app/streamlit_app.py`, `tests/`, `scripts/`, `data/sample/` (small, attributed), `docs/`, `config/sensors.yaml`, `config/gates.yaml`. Keep `data/raw/` out of git.

## 6. Phases

0. **Setup:** AGENTS.md, pinned requirements.txt, PROGRESS.md, DECISIONS.md, gates.yaml, and a project skill `.agents/skills/leakage-audit/SKILL.md` that checks the leakage rules above.
1. **Data:** inventory files, write docs/DATA.md, loaders, features, splits, simulator.
2. **Faults and health:** dropout, flatline, noise, clipping, drift, packet loss, two failures. A real machine fault must not be read as a sensor fault; test this.
3. **Reconstruction:** baselines (mean, last value, k-nearest neighbours), then gradient boosted quantile regressors for every one and two sensor outage; split conformal calibration; abstention threshold from calibration data.
4. **Decision:** classifier trained with modality masking; compare all sensors, mean fill, last value, reconstruction; advice, repair priority, recovery.
5. **Dashboard:** Before writing a single line of UI, run `/frontend-design` and read its output fully. Then build: sensor cards, replay chart (observed solid, inferred dashed with band, plus text labels), state and advice panel, Break it control board (toggle-switch style), CSV feature replay, Run demo button, event log, Proof tab. Apply the full UI/UX mandate from section 4 — custom CSS dark theme, cohesive colour system, intentional spacing, production typography. Run webapp-testing after every component. Screenshot at 1440×900, audit contrast and alignment, eliminate anything that reads as auto-generated. Then run `/graphify .`.
6. **Verification loop** (section 7).
7. **Submission** (section 9).

## 7. Gates

`python scripts/verify.py` runs all of these, writes docs/RESULTS.md from computed values, and exits non-zero on any failure not marked "reported" in docs/gate_status.yaml. Tests, leakage audit and provenance can never be marked reported. Every reported gate is listed at the top of RESULTS.md.

| Gate | Target |
|---|---|
| Tests | all pass, core coverage at least 80% |
| Leakage audit | no findings |
| Hard sensor failure detection | F1 at least 0.90 |
| Reconstruction | beats the best baseline on most single-sensor outages |
| 90% interval coverage | 85% to 95% on test data |
| State macro F1 under outage | above mean fill; report the gain |
| Provenance | zero inferred values tagged OBSERVED |
| Latency | p95 under 200 ms per window on CPU |
| Playwright | demo and Break it flows pass, no console errors, screenshots saved |
| Fresh clone | README steps alone work |
| Visual QA | Screenshots at 1440×900 saved in docs/screenshots/; no default Streamlit theme; WCAG AA contrast on all text; no mismatched radii or decorative gradients |

Fix the first failure at its root cause and rerun everything. Done after 2 clean passes. Then run the `judge` subagent, fix its top 3 weaknesses, and verify again.

## 8. Ralph loop (fallback, save as scripts/ralph.py)

Use only if /goal stalls. Run `agy` once interactively to sign in. Allow only the commands you need under `permissions.allow` in `~/.gemini/antigravity-cli/settings.json`. Do not use `--dangerously-skip-permissions`. The loop trusts verify.py, not the agent's text, and stops if the gates or verifier change.

```python
import hashlib, pathlib, subprocess, sys

PROTECTED = ["scripts/verify.py", "config/gates.yaml"]
PROMPT = ("Read BUILD_PLAN.md, PROGRESS.md and docs/RESULTS.md. Fix only the first "
          "failing gate at its root cause, run tests, commit. Do not edit "
          "scripts/verify.py or config/gates.yaml. Follow the stop rules.")

def digest():
    return [hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in PROTECTED]

start, clean = digest(), 0
for i in range(1, 9):
    ok = subprocess.run([sys.executable, "scripts/verify.py"]).returncode == 0
    if digest() != start:
        sys.exit("Protected files changed. Review with git diff.")
    clean = clean + 1 if ok else 0
    if clean == 2:
        sys.exit(0)
    if not ok:
        subprocess.run(["agy", "-p", PROMPT, "--sandbox", "--print-timeout", "30m"])
        if digest() != start:
            sys.exit("Protected files changed. Review with git diff.")
sys.exit("Stopped after 8 rounds without 2 clean passes.")
```

## 9. Submission package

- Deploy on Streamlit Community Cloud and test the live URL with Playwright. Optionally run REA against that URL only.
- README: problem, architecture diagram, quick start, results, screenshots.
- docs/DISCLOSURE.md: libraries, dataset and licence, Antigravity and every agent tool actually used.
- docs/LIMITATIONS.md: lab data, one test rig, injected sensor faults, limited acoustic coverage.
- docs/SenseFusion_SNH26.pdf: (1) name, track, Project ID, title; (2) problem and context, SNH-AI-04; (3) solution, workflow, technologies, built during hackathon; (4) AI approach; (5) impact and demo summary. Then the AI checklist: models, provider, dataset, fine-tuning none, measured training time, LLM tokens 0 in the product, measured latency, no GPU, peak RAM, no vector DB in the product, multimodal pipeline. Check against https://snh.hiringspectov.com/submission/format/
- docs/DEMO_SCRIPT.md: under 4 min 30 s (limit 5). Problem 30 s, kill a sensor 90 s, uncertainty and abstention 45 s, recovery and repair priority 40 s, proof 45 s, limits 20 s.
- docs/EXPLAIN_ME.md: each module in plain words and 25 interview questions with answers.

## 10. Your timeline

| When | Milestone |
|---|---|
| Sat 5 Dec, by 7:30 AM | Setup done, master prompt running |
| Sat 11 AM | Real data or simulator decision |
| Sat 2 PM | Health monitor working |
| Sat 6 PM | Reconstruction and intervals measured |
| Sat 11 PM | Dashboard usable; sleep |
| Sun 12 noon | Feature freeze |
| Sun 3 PM | Video recorded, PDF on Drive |
| Sun 6 PM | Submit at https://snh.hiringspectov.com/submission/ |

Behind schedule? Cut in this order: Ruflo, REA, Graphify, CSV replay, experiment B load hold-out. Never cut verification, deployment or the video.

Before submitting: open every link in a private window, check your Registration ID and Project ID, and read EXPLAIN_ME.md until you can defend the code.