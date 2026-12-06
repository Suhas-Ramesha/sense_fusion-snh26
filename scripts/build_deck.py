"""Generate SNH'26 6-slide 16:9 presentation as PDF (Playwright) and PPTX (python-pptx)."""

from __future__ import annotations

import base64
from pathlib import Path

from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[1]
OUT_PDF = ROOT / "docs/SenseFusion_SNH26.pdf"
OUT_PPTX = ROOT / "docs/SenseFusion_SNH26.pptx"
SLIDES_DIR = ROOT / "docs/deck_slides"


def _b64_img(rel_path: str) -> str:
    p = ROOT / rel_path
    if not p.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def build_html() -> str:
    img_healthy = _b64_img("docs/screenshots/react_healthy.png")
    img_breakit = _b64_img("docs/screenshots/react_breakit_exp_b.png")
    img_tutorial = _b64_img("docs/screenshots/react_tutorial_spotlight.png")

    logo_svg = """
    <svg width="52" height="52" viewBox="0 0 44 44" fill="none">
      <rect x="1.5" y="1.5" width="41" height="41" rx="10" fill="#161b22" stroke="#262c36" stroke-width="1.5"/>
      <path d="M8 25L14 14L20 29L26 12L31 22L36 18" stroke="#58a6ff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="14" cy="14" r="2.6" fill="#2ea043"/>
      <circle cx="26" cy="12" r="2.6" fill="#d29922"/>
    </svg>
    """

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');
  @page {{ size: 1280px 720px; margin: 0; }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    background: #0F1117;
    color: #E6EDF3;
    font-family: 'Inter', -apple-system, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .mono {{ font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }}
  .slide {{
    width: 1280px;
    height: 720px;
    padding: 32px 50px 26px;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    background-color: #0F1117;
    background-image:
      radial-gradient(ellipse 70% 45% at 50% -5%, rgba(88, 166, 255, 0.14), transparent 70%),
      radial-gradient(rgba(139, 148, 158, 0.15) 1px, transparent 1px);
    background-size: 100% 100%, 24px 24px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .slide:last-child {{ page-break-after: auto; }}
  .slide-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid #262C36;
    padding-bottom: 14px;
    margin-bottom: 20px;
  }}
  .sec-tag {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    font-weight: 600;
    color: #58A6FF;
    background: rgba(88, 166, 255, 0.12);
    border: 1px solid rgba(88, 166, 255, 0.35);
    padding: 4px 10px;
    border-radius: 5px;
  }}
  .slide-title {{ font-size: 28px; font-weight: 800; letter-spacing: -0.02em; margin: 0; }}
  .card {{
    background: rgba(22, 27, 34, 0.94);
    border: 1px solid #262C36;
    border-radius: 10px;
    padding: 18px 20px;
  }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }}
  .muted {{ color: #8B949E; }}
  .pill {{
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 4px;
  }}
  .pill-g {{ color: #2EA043; background: rgba(46,160,67,0.14); border: 1px solid rgba(46,160,67,0.4); }}
  .pill-a {{ color: #D29922; background: rgba(210,153,34,0.14); border: 1px solid rgba(210,153,34,0.4); }}
  .pill-r {{ color: #F85149; background: rgba(248,81,73,0.14); border: 1px solid rgba(248,81,73,0.4); }}
  .pill-b {{ color: #58A6FF; background: rgba(88,166,255,0.14); border: 1px solid rgba(88,166,255,0.4); }}
  .foot {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 11px;
    color: #6E7681;
    border-top: 1px solid #262C36;
    padding-top: 10px;
    margin-top: 14px;
  }}
  h3 {{ margin: 0 0 8px 0; font-size: 16px; font-weight: 700; color: #E6EDF3; }}
  p, li {{ font-size: 13.5px; line-height: 1.5; color: #C9D1D9; margin: 0 0 6px 0; }}
  ul {{ margin: 0; padding-left: 18px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ padding: 8px 12px; border-bottom: 1px solid #262C36; text-align: left; }}
  th {{ color: #8B949E; font-weight: 600; background: #161B22; }}
  .shot {{ width: 100%; border-radius: 8px; border: 1px solid #262C36; display: block; }}
</style>
</head>
<body>

<!-- SLIDE 1: 01 BASIC INFORMATION -->
<section class="slide">
  <div class="slide-head">
    <div style="display:flex;align-items:center;gap:14px;">
      {logo_svg}
      <div>
        <div class="sec-tag">01 · BASIC INFORMATION</div>
        <h1 class="slide-title" style="margin-top:6px;">SenseFusion</h1>
      </div>
    </div>
    <span class="pill pill-b">SpectoV SNH&apos;26 · SNH-AI-04</span>
  </div>

  <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px;">
    <div class="card" style="padding:28px 32px;border-left:5px solid #58A6FF;">
      <div class="mono" style="font-size:12px;color:#58A6FF;margin-bottom:8px;">PROJECT TITLE</div>
      <div style="font-size:32px;font-weight:800;letter-spacing:-0.02em;line-height:1.2;">
        SenseFusion: Uncertainty-Aware Sensor Outage &amp; Fault Diagnosis
      </div>
      <div style="font-size:17px;color:#8B949E;margin-top:10px;">
        &ldquo;When a machine sensor fails, estimate what it would have shown, quantify how unsure you are, and <strong style="color:#E6EDF3;">never present a guess as a measurement.</strong>&rdquo;
      </div>
    </div>

    <div class="grid-4">
      <div class="card">
        <div class="mono muted" style="font-size:11px;">FULL NAME</div>
        <div style="font-size:18px;font-weight:700;margin-top:6px;">Suhas Ramesha</div>
        <div class="muted" style="font-size:12px;margin-top:4px;">rsuhas319@gmail.com</div>
      </div>
      <div class="card">
        <div class="mono muted" style="font-size:11px;">TRACK NAME</div>
        <div style="font-size:18px;font-weight:700;margin-top:6px;color:#58A6FF;">AI Track</div>
        <div class="muted" style="font-size:12px;margin-top:4px;">Multimodal Predictive AI</div>
      </div>
      <div class="card">
        <div class="mono muted" style="font-size:11px;">PROJECT ID</div>
        <div class="mono" style="font-size:18px;font-weight:700;margin-top:6px;">SNH-AI-04</div>
        <div class="muted" style="font-size:12px;margin-top:4px;">[Insert Portal Project ID]</div>
      </div>
      <div class="card">
        <div class="mono muted" style="font-size:11px;">RUNTIME PROFILE</div>
        <div class="mono" style="font-size:18px;font-weight:700;margin-top:6px;color:#2EA043;">24.9 ms p95</div>
        <div class="muted" style="font-size:12px;margin-top:4px;">CPU-only · 0 LLM Tokens</div>
      </div>
    </div>
  </div>

  <div class="foot">
    <span>SenseFusion · SNH&apos;26 Submission</span>
    <span class="mono">github.com/Suhas-Ramesha/sense_fusion-snh26 · Slide 1 / 6</span>
  </div>
</section>

<!-- SLIDE 2: 02 PROBLEM & CONTEXT -->
<section class="slide">
  <div class="slide-head">
    <div>
      <div class="sec-tag">02 · PROBLEM &amp; CONTEXT</div>
      <h1 class="slide-title" style="margin-top:6px;">Why Silent Sensor Imputation Fails on the Factory Floor</h1>
    </div>
    <span class="pill pill-r">Challenge: SNH-AI-04</span>
  </div>

  <div class="grid-2" style="flex:1;align-items:stretch;">
    <div style="display:flex;flex-direction:column;gap:16px;">
      <div class="card" style="flex:1;border-left:4px solid #F85149;">
        <h3>Problem Statement</h3>
        <p>Industrial rotating machines rely on synchronized multi-modal sensors (vibration, acoustic, temperature, motor current) to catch bearing and shaft faults early.</p>
        <p>In real deployments, sensors suffer <strong>dropouts, flatlines, broadband noise, rail clipping, drift, and packet loss</strong>. Conventional AI pipelines either crash on missing channels or silently fill averages—<strong>presenting a guess as a real measurement</strong>.</p>
      </div>
      <div class="card" style="flex:1;">
        <h3>Target Users &amp; Stakeholders</h3>
        <ul>
          <li><strong>Plant Maintenance Engineers</strong> — need clear <em>Continue / Inspect / Stop &amp; check</em> guidance with honest confidence.</li>
          <li><strong>Reliability &amp; Operations Leads</strong> — need ranked repair priority to minimize downtime.</li>
          <li><strong>Industrial AI / Safety Auditors</strong> — require traceable provenance logs (what was observed vs. inferred).</li>
        </ul>
      </div>
    </div>

    <div style="display:flex;flex-direction:column;gap:16px;">
      <div class="card" style="flex:1;">
        <h3>Why This Problem Matters</h3>
        <p>Unplanned bearing or shaft failures cost factories thousands per hour, yet false-alarm shutdowns from a broken sensor wire waste just as much.</p>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px;">
          <div style="background:#1C2128;border:1px solid #262C36;border-radius:8px;padding:10px;">
            <span class="pill pill-r">Standard AI</span>
            <p style="font-size:12px;margin-top:6px;">Treats imputed values as real; confuses a cracked bearing with a broken sensor; never abstains.</p>
          </div>
          <div style="background:#1C2128;border:1px solid #262C36;border-radius:8px;padding:10px;">
            <span class="pill pill-g">SenseFusion</span>
            <p style="font-size:12px;margin-top:6px;">Tags every number <span class="mono">OBSERVED</span>, <span class="mono">INFERRED</span>, or <span class="mono">UNAVAILABLE</span> with 90% conformal bounds.</p>
          </div>
        </div>
      </div>
      <div class="card" style="border-left:4px solid #58A6FF;">
        <h3>Mapped Hackathon Challenge</h3>
        <p><strong>SNH-AI-04 (AI Track)</strong> — Resilient multimodal industrial fault diagnosis under sensor outages with calibrated uncertainty and human-in-the-loop safety.</p>
      </div>
    </div>
  </div>

  <div class="foot">
    <span>SenseFusion · Problem &amp; Context</span>
    <span class="mono">Slide 2 / 6</span>
  </div>
</section>

<!-- SLIDE 3: 03 SOLUTION OVERVIEW -->
<section class="slide">
  <div class="slide-head">
    <div>
      <div class="sec-tag">03 · SOLUTION OVERVIEW</div>
      <h1 class="slide-title" style="margin-top:6px;">End-to-End Uncertainty-Aware Pipeline</h1>
    </div>
    <span class="pill pill-g">3 Datasets · 13,000+ Windows</span>
  </div>

  <div style="display:flex;flex-direction:column;gap:16px;flex:1;">
    <div class="card" style="padding:18px 22px;">
      <div class="mono muted" style="font-size:11px;margin-bottom:10px;">SYSTEM ARCHITECTURE WORKFLOW</div>
      <svg width="100%" height="94" viewBox="0 0 1140 94" fill="none">
        <rect x="2" y="12" width="160" height="70" rx="8" fill="#1C2128" stroke="#262C36"/>
        <text x="82" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">1. Data &amp; Windows</text>
        <text x="82" y="62" fill="#8B949E" font-size="11" text-anchor="middle">KAIST + AI4I (1s / 22 feat)</text>

        <path d="M164 47 H194" stroke="#58A6FF" stroke-width="2" marker-end="url(#arr)"/>

        <rect x="196" y="12" width="170" height="70" rx="8" fill="#1C2128" stroke="#2EA043"/>
        <text x="281" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">2. Health Monitor</text>
        <text x="281" y="62" fill="#2EA043" font-size="11" text-anchor="middle">6 fault types (F1=1.000)</text>

        <path d="M368 47 H398" stroke="#58A6FF" stroke-width="2"/>

        <rect x="400" y="12" width="185" height="70" rx="8" fill="#1C2128" stroke="#D29922"/>
        <text x="492" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">3. CQR Reconstructor</text>
        <text x="492" y="62" fill="#D29922" font-size="11" text-anchor="middle">GBR Quantiles + 90% Band</text>

        <path d="M587 47 H617" stroke="#58A6FF" stroke-width="2"/>

        <rect x="619" y="12" width="165" height="70" rx="8" fill="#1C2128" stroke="#F85149"/>
        <text x="701" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">4. Abstention Gate</text>
        <text x="701" y="62" fill="#F85149" font-size="11" text-anchor="middle">&lt;2 sensors → Refuse</text>

        <path d="M786 47 H816" stroke="#58A6FF" stroke-width="2"/>

        <rect x="818" y="12" width="160" height="70" rx="8" fill="#1C2128" stroke="#58A6FF"/>
        <text x="898" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">5. Masked Classifier</text>
        <text x="898" y="62" fill="#58A6FF" font-size="11" text-anchor="middle">Advice + Repair Rank</text>

        <path d="M980 47 H1008" stroke="#58A6FF" stroke-width="2"/>

        <rect x="1010" y="12" width="128" height="70" rx="8" fill="#1C2128" stroke="#262C36"/>
        <text x="1074" y="42" fill="#E6EDF3" font-size="13" font-weight="700" text-anchor="middle">6. Console</text>
        <text x="1074" y="62" fill="#8B949E" font-size="11" text-anchor="middle">Trust Receipt JSON</text>
      </svg>
    </div>

    <div class="grid-2" style="flex:1;">
      <div class="card">
        <h3>Key Technologies Leveraged</h3>
        <ul>
          <li><strong>ML &amp; Signal Processing</strong>: Python 3.11, NumPy, SciPy, pandas, scikit-learn (<span class="mono">GradientBoostingRegressor</span>, <span class="mono">HistGradientBoostingClassifier</span>, <span class="mono">KNeighborsRegressor</span>), <span class="mono">nptdms</span>.</li>
          <li><strong>Backend &amp; Frontend</strong>: FastAPI, Uvicorn, React 18, Vite, Recharts, Framer Motion, plus Streamlit + Plotly fallback.</li>
          <li><strong>Verification</strong>: <span class="mono">pytest</span> + <span class="mono">pytest-cov</span> (93% coverage), Playwright visual QA, leakage-audit suite.</li>
        </ul>
      </div>
      <div class="card">
        <h3>Built During the Hackathon</h3>
        <ul>
          <li>Full KAIST (<span class="mono">.mat</span>/<span class="mono">.tdms</span>) + UCI AI4I 2020 loaders, leakage-safe contiguous splits with guard gaps, and seeded simulator.</li>
          <li>All 6 fault injectors, health monitor, 1- &amp; 2-sensor CQR reconstructor, abstention policy, repair priority, and 3-window probation tracker.</li>
          <li>Production React + FastAPI console with Spotlight Tutorial, live oscilloscope, 10-Q&amp;A drawer, CSV upload, and Trust Receipts.</li>
        </ul>
      </div>
    </div>
  </div>

  <div class="foot">
    <span>SenseFusion · Solution Overview</span>
    <span class="mono">Slide 3 / 6</span>
  </div>
</section>

<!-- SLIDE 4: 04 TRACK-SPECIFIC GUIDANCE (AI) -->
<section class="slide">
  <div class="slide-head">
    <div>
      <div class="sec-tag">04 · TRACK-SPECIFIC GUIDANCE — AI</div>
      <h1 class="slide-title" style="margin-top:6px;">Multimodal ML + Split Conformal Uncertainty</h1>
    </div>
    <span class="pill pill-b">CPU-Only · Zero LLM Hallucination</span>
  </div>

  <div style="display:flex;flex-direction:column;gap:16px;flex:1;">
    <div class="card" style="border-left:4px solid #58A6FF;">
      <h3>AI Approach: Multimodal Feature Fusion + Conformalized Quantile Regression (CQR)</h3>
      <p>Instead of brittle raw-waveform generation or LLM guessing, SenseFusion extracts <strong>22 domain-grounded physical features</strong> per 1-second window across Vibration, Acoustic, Temperature, and Current. All models are split strictly on <strong>contiguous time blocks with guard gaps</strong> before any fitting or calibration.</p>
    </div>

    <div class="grid-2" style="flex:1;">
      <div class="card">
        <span class="pill pill-g">Component 1</span>
        <h3 style="margin-top:8px;">SensorHealthMonitor</h3>
        <p>Learns per-channel healthy envelopes across <em>both</em> Normal and faulted machines, distinguishing real bearing faults from sensor failures (<span class="mono">dropout</span>, <span class="mono">flatline</span>, <span class="mono">noise</span>, <span class="mono">clipping</span>, <span class="mono">drift</span>, <span class="mono">packet_loss</span>) at <strong>F1 = 1.000</strong>.</p>
      </div>
      <div class="card">
        <span class="pill pill-a">Component 2</span>
        <h3 style="margin-top:8px;">CrossModalReconstructor (CQR)</h3>
        <p>Trains <span class="mono">q=0.05, 0.50, 0.95</span> Gradient Boosted Quantile Regressors for every 1- and 2-sensor outage mask, then shifts bounds on <span class="mono">cal_df</span> for finite-sample <strong>89.1%–91.6% coverage</strong>.</p>
      </div>
      <div class="card">
        <span class="pill pill-b">Component 3</span>
        <h3 style="margin-top:8px;">ModalityMaskedClassifier</h3>
        <p><span class="mono">HistGradientBoostingClassifier</span> trained with 1- and 2-modality masking + availability flags, attenuating confidence honestly by observed sensor fraction (never stuck at 100%).</p>
      </div>
      <div class="card">
        <span class="pill pill-r">Component 4</span>
        <h3 style="margin-top:8px;">Abstention, Repair Priority &amp; Probation</h3>
        <p>Abstains when &lt;2 sensors remain or conformal width exceeds calibration limits; ranks repairs by uncertainty reduction; enforces 3-window probation before trusting returning sensors.</p>
      </div>
    </div>
  </div>

  <div class="foot">
    <span>SenseFusion · AI Track Guidance</span>
    <span class="mono">Slide 4 / 6</span>
  </div>
</section>

<!-- SLIDE 5: 05 IMPACT & DEMO SUMMARY -->
<section class="slide">
  <div class="slide-head">
    <div>
      <div class="sec-tag">05 · IMPACT &amp; DEMO SUMMARY</div>
      <h1 class="slide-title" style="margin-top:6px;">Honest Industrial AI in Action</h1>
    </div>
    <span class="pill pill-g">Verified on 2 Independent Datasets</span>
  </div>

  <div class="grid-2" style="flex:1;align-items:stretch;">
    <div style="display:flex;flex-direction:column;gap:14px;">
      <div class="card">
        <h3>Expected Impact &amp; Value</h3>
        <ul>
          <li><strong>Zero Silent Misdiagnosis</strong>: Eliminates hidden imputation; operators see <span class="mono">OBSERVED</span> vs. <span class="mono">INFERRED</span> + 90% bounds.</li>
          <li><strong>Faster Maintenance Triage</strong>: Repair Priority pinpoints which failed sensor restores the most certainty first.</li>
          <li><strong>Edge-Ready Economics</strong>: Runs in <strong>24.92 ms p95</strong> on CPU with zero GPU and zero API cost.</li>
        </ul>
      </div>
      <div class="card">
        <h3>Key Differentiators &amp; Innovation</h3>
        <ul>
          <li><strong>3-Window Probation</strong> prevents flickering sensors from corrupting predictions.</li>
          <li><strong>Machine vs. Sensor Fault Separation</strong> + <strong>Thermal Leakage Audit</strong> (<span class="mono">temp_only_F1</span> exposed honestly).</li>
          <li><strong>Cross-Dataset Proven</strong>: Beats Mean &amp; 5-NN baselines on <strong>4/4 sensors</strong> on UCI AI4I 2020 (10,000 cycles, 91.6% coverage).</li>
        </ul>
      </div>
      <div class="card" style="border-left:4px solid #D29922;">
        <h3>Jury Demo Flow (What to Notice)</h3>
        <p style="font-size:12.5px;"><strong>1.</strong> Normal baseline (<span class="mono">Continue</span>) → <strong>2.</strong> Flip <span class="mono">Kill Vibration</span> (<span class="mono">INFERRED</span> + conformal band + broken oscilloscope) → <strong>3.</strong> Kill 3 sensors (Abstention → <span class="mono">Stop and check</span>) → <strong>4.</strong> Restore through <span class="mono">PROBATION (1/3→3/3)</span> → <strong>5.</strong> Download Trust Receipt JSON.</p>
      </div>
    </div>

    <div style="display:flex;flex-direction:column;gap:12px;">
      <div class="card" style="padding:10px;">
        <img class="shot" src="{img_breakit}" alt="Break-it Mode Exp B" style="max-height:225px;object-fit:cover;object-position:top;" />
      </div>
      <div class="card" style="padding:10px;">
        <img class="shot" src="{img_tutorial}" alt="Spotlight Tutorial" style="max-height:195px;object-fit:cover;object-position:top;" />
      </div>
    </div>
  </div>

  <div class="foot">
    <span>SenseFusion · Impact &amp; Demo Summary</span>
    <span class="mono">Slide 5 / 6</span>
  </div>
</section>

<!-- SLIDE 6: AI TRACK CHECKLIST -->
<section class="slide">
  <div class="slide-head">
    <div>
      <div class="sec-tag">TRACK CHECKLIST · FOR AI TRACK</div>
      <h1 class="slide-title" style="margin-top:6px;">Mandatory AI Track Technical Checklist</h1>
    </div>
    <span class="pill pill-b">All Values Measured · Zero Fabrications</span>
  </div>

  <div class="card" style="padding:8px 14px;flex:1;">
    <table>
      <thead>
        <tr>
          <th style="width:28%;">Checklist Item</th>
          <th>SenseFusion Measured Specification</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><strong>Models used</strong></td><td><span class="mono">GradientBoostingRegressor</span> (<span class="mono">loss=&quot;quantile&quot;</span>, α=0.05, 0.50, 0.95), <span class="mono">HistGradientBoostingClassifier</span>, <span class="mono">KNeighborsRegressor</span> (baseline)</td></tr>
        <tr><td><strong>Model / provider</strong></td><td>Local open-source <span class="mono">scikit-learn 1.9.1</span> models (no external LLM or third-party inference API)</td></tr>
        <tr><td><strong>Dataset(s)</strong></td><td>1) <strong>KAIST Rotating Machine</strong> (CC BY 4.0): Exp A (5 recs, 300 windows) &amp; Exp B (45 recs, 2,700 windows, 0/2/4 Nm)<br/>2) <strong>UCI AI4I 2020 Predictive Maintenance</strong> (CC BY 4.0): Exp C (10,000 cycles, 5 failure classes)</td></tr>
        <tr><td><strong>Fine-tuning details</strong></td><td>None (classical tabular quantile &amp; gradient-boosted models trained from scratch on <span class="mono">train</span> splits; calibrated on <span class="mono">cal</span>)</td></tr>
        <tr><td><strong>Training time</strong></td><td>~10–15 s on CPU (Exp A + Exp B + Exp C startup fit + conformal calibration)</td></tr>
        <tr><td><strong>Token usage (2–3 scenarios)</strong></td><td><strong>0 LLM tokens</strong> in all product scenarios (Normal monitoring, 1–2 sensor outage reconstruction, 3-sensor abstention)</td></tr>
        <tr><td><strong>End-to-end latency</strong></td><td><strong>24.92 ms p95</strong> per 1-second window on CPU (target &lt; 200 ms; measured across full pipeline + Trust Receipt)</td></tr>
        <tr><td><strong>GPU used + VRAM / memory</strong></td><td><strong>No GPU</strong> (CPU-only); ~12.8 MB traced Python heap during Exp A fit &amp; calibration</td></tr>
        <tr><td><strong>Embedding / Vector DB details</strong></td><td>None in product (structured 22-feature physical telemetry vectors; no vector DB required)</td></tr>
        <tr><td><strong>Multimodal pipeline details</strong></td><td>25.6 kHz Vibration/Temp/Current + 51.2 kHz Acoustic → 1s aligned windows → 22 features → HealthMonitor → Split CQR Reconstructor → Abstention → Masked Classifier → Advice + Repair Priority + Probation → JSON Trust Receipt</td></tr>
      </tbody>
    </table>
  </div>

  <div class="foot">
    <span>SenseFusion · AI Track Checklist</span>
    <span class="mono">Slide 6 / 6</span>
  </div>
</section>

</body>
</html>
"""


def main() -> None:
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    html_path = SLIDES_DIR / "deck.html"
    html_path.write_text(build_html(), encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.wait_for_timeout(800)

        # Export crisp 16:9 PDF
        page.pdf(
            path=str(OUT_PDF),
            width="1280px",
            height="720px",
            print_background=True,
            prefer_css_page_size=True,
        )

        # Capture individual slide PNGs for PPTX assembly
        slides = page.locator("section.slide")
        count = slides.count()
        png_paths: list[Path] = []
        for i in range(count):
            out_png = SLIDES_DIR / f"slide_{i+1:02d}.png"
            slides.nth(i).screenshot(path=str(out_png))
            png_paths.append(out_png)

        browser.close()

    # Assemble 16:9 PPTX
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
    for png in png_paths:
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(str(png), Inches(0), Inches(0), width=prs.slide_width, height=prs.slide_height)
    prs.save(str(OUT_PPTX))
    print(f"Generated {OUT_PDF} and {OUT_PPTX} ({count} slides)")


if __name__ == "__main__":
    main()
