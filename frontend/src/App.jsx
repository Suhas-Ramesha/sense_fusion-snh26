import React, { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  Compass,
  Copy,
  Download,
  HelpCircle,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
  StepForward,
  Upload,
  Wrench,
  X,
  Zap,
} from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { COMMON_QUERIES } from "./faqData";
import AnimatedNumber from "./components/AnimatedNumber";
import PipelineStrip from "./components/PipelineStrip";
import SpotlightCard from "./components/SpotlightCard";

const FAULT_MODES = ["dropout", "flatline", "noise", "clipping", "drift", "packet_loss"];

const DEMO_STORY = [
  { start: 0, end: 1, title: "1/4 · Healthy Baseline", desc: "All 4 sensors are healthy and OBSERVED (solid green). Machine state is Normal with 100% redundancy." },
  { start: 2, end: 3, title: "2/4 · Sensor Outage Injected", desc: "Vibration failed! SenseFusion isolates the broken sensor, reconstructs it from Acoustic + Temp + Current, and draws the 90% Conformal Band (dashed amber)." },
  { start: 4, end: 5, title: "3/4 · Self-Healing Probation", desc: "Vibration came back online, but SenseFusion holds it in PROBATION (1/3 → 2/3) to confirm it isn't flickering before trusting it." },
  { start: 6, end: 7, title: "4/4 · Fully Recovered", desc: "3 consecutive healthy windows passed! Vibration returns to green OBSERVED and full confidence is restored." },
];

function SenseLogo({ animated = false, size = 38 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 44 44" fill="none">
      <rect x="1.5" y="1.5" width="41" height="41" rx="10" fill="#161b22" stroke="#262c36" strokeWidth="1.5" />
      {animated && (
        <circle
          cx="22"
          cy="22"
          r="16"
          stroke="#58a6ff"
          strokeOpacity="0.28"
          strokeWidth="1.5"
          className="sf-splash-ring"
        />
      )}
      <path
        d="M8 25L14 14L20 29L26 12L31 22L36 18"
        stroke="#58a6ff"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        className={animated ? "sf-splash-path" : ""}
      />
      <circle cx="14" cy="14" r="2.6" fill="#2ea043" />
      <circle cx="26" cy="12" r="2.6" fill="#d29922" />
    </svg>
  );
}

export default function App() {
  const [experiments, setExperiments] = useState(null);
  const [splashVisible, setSplashVisible] = useState(true);
  const [expId, setExpId] = useState("A");
  const [cid, setCid] = useState("0Nm_Normal");
  const [faultMode, setFaultMode] = useState("dropout");
  const [killed, setKilled] = useState({
    vibration: false,
    acoustic: false,
    temperature: false,
    current: false,
  });
  const [chartMod, setChartMod] = useState("vibration");
  const [playing, setPlaying] = useState(false);
  const [demoRunning, setDemoRunning] = useState(false);
  const [demoPhase, setDemoPhase] = useState(null);
  const [tutorialStep, setTutorialStep] = useState(null);
  const [faqOpen, setFaqOpen] = useState(false);
  const [faqFilter, setFaqFilter] = useState("All");
  const [activeTab, setActiveTab] = useState("proof");
  const [history, setHistory] = useState([]);
  const [events, setEvents] = useState([]);
  const [latest, setLatest] = useState(null);
  const [copied, setCopied] = useState(false);
  const [uploadMsg, setUploadMsg] = useState("");

  const fileRef = useRef(null);
  const demoCancelRef = useRef(false);
  const stateRef = useRef({
    winIdx: 0,
    seqIdx: 0,
    trackerState: {},
    trackerStreaks: {},
  });

  useEffect(() => {
    const tStart = Date.now();
    fetch("/api/experiments")
      .then((r) => r.json())
      .then((data) => {
        setExperiments(data.experiments);
        const wait = Math.max(0, 1200 - (Date.now() - tStart));
        setTimeout(() => setSplashVisible(false), wait);
      })
      .catch(() => setSplashVisible(false));
  }, []);

  const exp = experiments?.[expId];

  const evalStep = async ({
    overrideExpId = expId,
    overrideCid = cid,
    overrideKilled = killed,
    overrideFault = faultMode,
    resetFirst = false,
  } = {}) => {
    if (resetFirst) {
      stateRef.current = { winIdx: 0, seqIdx: 0, trackerState: {}, trackerStreaks: {} };
    }
    const s = stateRef.current;
    const res = await fetch("/api/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        experiment: overrideExpId,
        condition_id: overrideCid,
        window_idx: s.winIdx,
        seq_idx: s.seqIdx,
        fault_mode: overrideFault,
        killed: overrideKilled,
        tracker_state: s.trackerState,
        tracker_streaks: s.trackerStreaks,
      }),
    }).then((r) => r.json());

    s.winIdx += 1;
    s.seqIdx += 1;
    s.trackerState = res.tracker_state;
    s.trackerStreaks = res.tracker_streaks;

    setLatest(res);
    setHistory((prev) => {
      const next = resetFirst ? [] : [...prev];
      next.push({ seq: res.seq_idx, cards: res.cards });
      return next.slice(-26);
    });
    setEvents((prev) => {
      const next = resetFirst ? [] : [...prev];
      next.unshift({
        seq: res.seq_idx,
        window_idx: res.window_idx,
        prediction: res.prediction,
        confidence: `${Math.round(res.confidence * 100)}%`,
        advice: res.advice.action,
        vib_state: res.cards.vibration?.state || "—",
        latency: `${res.latency_ms} ms`,
      });
      return next.slice(0, 20);
    });
    return res;
  };

  useEffect(() => {
    if (!exp) return;
    setPlaying(false);
    demoCancelRef.current = true;
    setDemoRunning(false);
    setDemoPhase(null);
    const validCid = exp.conditions.includes(cid) ? cid : exp.conditions[0];
    if (validCid !== cid) setCid(validCid);
    if (!exp.modalities.includes(chartMod)) setChartMod(exp.modalities[0]);

    (async () => {
      stateRef.current = { winIdx: 0, seqIdx: 0, trackerState: {}, trackerStreaks: {} };
      setHistory([]);
      setEvents([]);
      for (let i = 0; i < 4; i += 1) {
        await evalStep({ overrideExpId: expId, overrideCid: validCid, overrideKilled: killed, resetFirst: i === 0 });
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expId, cid, Boolean(exp)]);

  useEffect(() => {
    if (!playing || !exp) return undefined;
    const id = setInterval(() => {
      evalStep();
    }, 900);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, expId, cid, faultMode, killed, Boolean(exp)]);

  // Auto-advance Tutorial steps based on user interaction
  useEffect(() => {
    if (tutorialStep === 2 && killed.vibration) {
      setTutorialStep(3);
    } else if (tutorialStep === 4 && !killed.vibration) {
      setTutorialStep(5);
    } else if (tutorialStep === 5 && latest?.cards?.vibration?.state === "HEALTHY") {
      setTutorialStep(6);
    }
  }, [tutorialStep, killed.vibration, latest]);

  const handleToggleKill = (mod) => {
    const nextKilled = { ...killed, [mod]: !killed[mod] };
    setKilled(nextKilled);
    evalStep({ overrideKilled: nextKilled });
  };

  // Slowed-down narrated Run Demo (~1.7 s per step)
  const handleRunDemo = async () => {
    setPlaying(false);
    demoCancelRef.current = false;
    setDemoRunning(true);
    stateRef.current = { winIdx: 0, seqIdx: 0, trackerState: {}, trackerStreaks: {} };
    setHistory([]);
    setEvents([]);

    for (let k = 0; k < 8; k += 1) {
      if (demoCancelRef.current) break;
      const phase = DEMO_STORY.find((p) => k >= p.start && k <= p.end);
      setDemoPhase(phase);
      const demoKill = {
        vibration: k >= 2 && k <= 3,
        acoustic: false,
        temperature: false,
        current: false,
      };
      setKilled(demoKill);
      await evalStep({ overrideKilled: demoKill, resetFirst: k === 0 });
      if (k < 7) {
        await new Promise((r) => setTimeout(r, 1750));
      }
    }
    setKilled({ vibration: false, acoustic: false, temperature: false, current: false });
    setDemoRunning(false);
  };

  const handleReset = async () => {
    demoCancelRef.current = true;
    setDemoRunning(false);
    setDemoPhase(null);
    setPlaying(false);
    const cleanKill = { vibration: false, acoustic: false, temperature: false, current: false };
    setKilled(cleanKill);
    stateRef.current = { winIdx: 0, seqIdx: 0, trackerState: {}, trackerStreaks: {} };
    setHistory([]);
    setEvents([]);
    for (let i = 0; i < 4; i += 1) {
      await evalStep({ overrideKilled: cleanKill, resetFirst: i === 0 });
    }
  };

  const startTutorial = async () => {
    await handleReset();
    setTutorialStep(1);
  };

  const handleCsvUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`/api/upload_csv?experiment=${expId}`, { method: "POST", body: form });
    if (!res.ok) {
      const err = await res.json();
      setUploadMsg(`Upload error: ${err.detail}`);
      return;
    }
    const data = await res.json();
    const expRes = await fetch("/api/experiments").then((r) => r.json());
    setExperiments(expRes.experiments);
    setCid(data.uploaded_conditions[0]);
    setUploadMsg(`Loaded ${data.rows} rows (${data.uploaded_conditions[0]})`);
    setTimeout(() => setUploadMsg(""), 4000);
  };

  const chartData = history.map((h) => {
    const c = h.cards[chartMod];
    return {
      x: h.seq,
      observed: c?.tag === "OBSERVED" ? c.value : null,
      inferred: c?.tag === "INFERRED" ? c.value : null,
      band: c?.tag === "INFERRED" && c.lower != null && c.upper != null ? [c.lower, c.upper] : null,
      unavail: c?.tag === "UNAVAILABLE",
    };
  });

  const unavailSpans = [];
  let spanStart = null;
  let spanPrev = null;
  for (const pt of chartData) {
    if (pt.unavail) {
      if (spanStart == null) spanStart = pt.x;
      spanPrev = pt.x;
    } else if (spanStart != null) {
      unavailSpans.push([spanStart, spanPrev]);
      spanStart = null;
      spanPrev = null;
    }
  }
  if (spanStart != null) unavailSpans.push([spanStart, spanPrev]);

  const killedMods = exp ? exp.modalities.filter((m) => killed[m]) : [];
  const wfMod = killedMods.includes(chartMod) ? chartMod : killedMods[0];
  const wfData =
    wfMod && latest?.waveforms?.[wfMod]
      ? latest.waveforms[wfMod].clean.map((v, i) => ({
          i,
          clean: v,
          actual: latest.waveforms[wfMod].actual[i],
        }))
      : null;

  const healthyCount = exp ? exp.modalities.filter((m) => latest?.cards?.[m]?.state === "HEALTHY").length : 0;
  const totalMods = exp ? exp.modalities.length : 4;
  const adviceAction = latest?.advice?.action || "Continue";
  const adviceColor =
    adviceAction === "Continue" ? "#2ea043" : adviceAction === "Inspect" ? "#d29922" : "#f85149";

  const filteredFaqs =
    faqFilter === "All" ? COMMON_QUERIES : COMMON_QUERIES.filter((f) => f.category === faqFilter);

  return (
    <>
      {/* Branded Splash Screen with Animated Logo, Orbital Halo & Motto */}
      <div className={`sf-splash ${!splashVisible ? "hidden" : ""}`}>
        <div className="sf-splash-halo">
          <SenseLogo animated size={78} />
        </div>
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: 30, fontWeight: 700, letterSpacing: "-0.02em" }}>SenseFusion</div>
          <div style={{ fontSize: 15, color: "#8b949e", marginTop: 8, maxWidth: 480, lineHeight: 1.5 }}>
            &ldquo;When a sensor fails, never present a guess as a measurement.&rdquo;
          </div>
        </div>
        <div className="mono" style={{ fontSize: 12, color: "#58a6ff", marginTop: 6 }}>
          INITIALIZING CONFORMAL UNCERTAINTY MODELS (KAIST EXP A &amp; B)...
        </div>
      </div>

      {exp && (
        <div className="sf-shell">
          {/* Header Navbar */}
          <div
            className="sf-card"
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              padding: "12px 18px",
              marginBottom: 14,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <SenseLogo size={38} />
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ fontSize: 19, fontWeight: 700 }}>SenseFusion</span>
                  <span style={{ fontSize: 12, color: "#8b949e" }}>
                    When a sensor fails, never present a guess as a measurement.
                  </span>
                </div>
                <div style={{ fontSize: 12, color: "#8b949e", marginTop: 2 }}>
                  {exp.title} · <span className="mono">{exp.total_windows}</span> 1s windows
                </div>
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <span
                className="mono"
                style={{
                  fontSize: 11,
                  padding: "5px 9px",
                  borderRadius: 4,
                  color: "#2ea043",
                  background: "rgba(46,160,67,0.12)",
                  border: "1px solid rgba(46,160,67,0.4)",
                }}
              >
                ● CPU {latest?.latency_ms ?? 0} ms
              </span>

              <button className="sf-btn" onClick={startTutorial}>
                <Compass size={14} color="#58a6ff" /> Tutorial
              </button>
              <button className="sf-btn" onClick={() => setFaqOpen(true)}>
                <HelpCircle size={14} color="#58a6ff" /> Common Queries (10)
              </button>

              <select
                className="sf-select"
                aria-label="Experiment"
                value={expId}
                onChange={(e) => setExpId(e.target.value)}
              >
                <option value="A">Exp A · 0 Nm · 4 Modalities (5 Recs)</option>
                <option value="B">Exp B · 0/2/4 Nm · 3 Modalities (45 Recs)</option>
              </select>
            </div>
          </div>

          {/* Interactive Tutorial Banner */}
          <AnimatePresence>
            {tutorialStep !== null && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.2 }}
                className="sf-card"
                style={{
                  padding: "14px 18px",
                  marginBottom: 14,
                  borderLeft: "4px solid #58a6ff",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 16,
                }}
              >
              <div>
                <div className="mono" style={{ fontSize: 11, color: "#58a6ff", marginBottom: 4 }}>
                  INTERACTIVE TUTORIAL · STEP {Math.min(tutorialStep, 5)} OF 5
                </div>
                {tutorialStep === 1 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Normal Operation:</strong> All {totalMods} sensors are green (<code>OBSERVED</code>) and
                    Advice says <code>Continue</code>. Click <strong>Next</strong> to learn how outages work.
                  </div>
                )}
                {tutorialStep === 2 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Break a Sensor:</strong> Flip the <strong>Kill Vibration</strong> toggle ON in the Break-it
                    Control Board on the right (or click <em>Break it for me</em>).
                  </div>
                )}
                {tutorialStep === 3 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Cross-Modal Inference:</strong> Vibration is now amber (<code>INFERRED</code>) with a 90%
                    conformal band, the oscilloscope shows the corrupted signal, and Repair Priority ranks what to fix.
                    Click <strong>Next</strong> when ready.
                  </div>
                )}
                {tutorialStep === 4 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Restore the Sensor:</strong> Flip <strong>Kill Vibration</strong> back OFF to simulate
                    reconnecting the sensor.
                  </div>
                )}
                {tutorialStep === 5 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Self-Healing Probation:</strong> Notice Vibration is in <code>PROBATION</code>, not green
                    yet! Click <strong>Step +1 s</strong> 3 times so SenseFusion verifies 3 stable seconds before
                    trusting it again.
                  </div>
                )}
                {tutorialStep === 6 && (
                  <div style={{ fontSize: 13 }}>
                    <strong>Tutorial Complete!</strong> Vibration passed 3/3 healthy windows and returned to{" "}
                    <code>OBSERVED</code>. Try killing 3 sensors at once to test <strong>Abstention</strong>!
                  </div>
                )}
              </div>

              <div style={{ display: "flex", gap: 8, flexShrink: 0 }}>
                {tutorialStep === 1 && (
                  <button className="sf-btn sf-btn-primary" onClick={() => setTutorialStep(2)}>
                    Next <ChevronRight size={14} />
                  </button>
                )}
                {tutorialStep === 2 && (
                  <button className="sf-btn sf-btn-primary" onClick={() => handleToggleKill("vibration")}>
                    Break it for me
                  </button>
                )}
                {tutorialStep === 3 && (
                  <button className="sf-btn sf-btn-primary" onClick={() => setTutorialStep(4)}>
                    Next <ChevronRight size={14} />
                  </button>
                )}
                {tutorialStep === 4 && (
                  <button className="sf-btn sf-btn-primary" onClick={() => handleToggleKill("vibration")}>
                    Restore for me
                  </button>
                )}
                {tutorialStep === 5 && (
                  <button className="sf-btn sf-btn-primary" onClick={() => evalStep()}>
                    <StepForward size={14} /> Step +1 s
                  </button>
                )}
                <button className="sf-btn" onClick={() => setTutorialStep(null)}>
                  Close
                </button>
              </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Narrated Demo Banner */}
          <AnimatePresence>
            {demoPhase && (
              <motion.div
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.22 }}
                className="sf-card"
                style={{
                  padding: "12px 18px",
                  marginBottom: 14,
                  borderLeft: "4px solid #d29922",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                }}
              >
                <div>
                  <div className="mono" style={{ fontSize: 11, color: "#d29922" }}>
                    NARRATED LIVE DEMO {demoRunning ? "· PLAYING" : "· COMPLETE"}
                  </div>
                  <div style={{ fontSize: 14, fontWeight: 600, marginTop: 2 }}>{demoPhase.title}</div>
                  <div style={{ fontSize: 13, color: "#8b949e", marginTop: 2 }}>{demoPhase.desc}</div>
                </div>
                {!demoRunning && (
                  <button className="sf-btn" onClick={() => setDemoPhase(null)}>
                    Dismiss
                  </button>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          {/* Controls Toolbar */}
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: 10,
              marginBottom: 16,
            }}
          >
            <select
              className="sf-select"
              style={{ minWidth: 240 }}
              aria-label="Machine Recording"
              value={cid}
              onChange={(e) => setCid(e.target.value)}
            >
              {exp.conditions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>

            <button className="sf-btn sf-btn-primary" onClick={handleRunDemo} disabled={demoRunning}>
              <Zap size={14} /> {demoRunning ? "Running demo..." : "Run demo"}
            </button>
            <button className="sf-btn" onClick={() => setPlaying((p) => !p)}>
              {playing ? <Pause size={14} /> : <Play size={14} />}
              {playing ? "Pause stream" : "Stream live"}
            </button>
            <button className="sf-btn" onClick={() => evalStep()}>
              <StepForward size={14} /> Step +1 s
            </button>
            <button className="sf-btn" onClick={handleReset}>
              <RotateCcw size={14} /> Reset
            </button>

            <input ref={fileRef} type="file" accept=".csv" style={{ display: "none" }} onChange={handleCsvUpload} />
            <button className="sf-btn" onClick={() => fileRef.current?.click()}>
              <Upload size={14} /> Upload CSV
            </button>
            {uploadMsg && (
              <span className="mono" style={{ fontSize: 12, color: "#2ea043" }}>
                {uploadMsg}
              </span>
            )}
          </div>

          {/* Live 5-Stage Pipeline Flow Strip */}
          <PipelineStrip
            healthyCount={healthyCount}
            totalMods={totalMods}
            abstain={Boolean(latest?.abstain)}
            adviceAction={adviceAction}
            activePulse={playing || demoRunning}
          />

          {/* Main 2-Column Workspace */}
          <div style={{ display: "grid", gridTemplateColumns: "1.85fr 1.15fr", gap: 18, alignItems: "start" }}>
            {/* Left Column */}
            <div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 14 }}>
                {exp.modalities.map((mod) => {
                  const meta = exp.modality_meta[mod];
                  const c = latest?.cards?.[mod];
                  const tag = c?.tag || "OBSERVED";
                  const borderColor =
                    tag === "OBSERVED" ? "#2ea043" : tag === "INFERRED" ? "#d29922" : "#f85149";
                  const pillBg =
                    tag === "OBSERVED"
                      ? "rgba(46,160,67,0.12)"
                      : tag === "INFERRED"
                      ? "rgba(210,153,34,0.12)"
                      : "rgba(248,81,73,0.12)";
                  const valText =
                    tag === "OBSERVED"
                      ? `${c?.value ?? "—"} ${meta.unit}`
                      : tag === "INFERRED"
                      ? `${c?.value} [${c?.lower}, ${c?.upper}]`
                      : "—";
                  const stateLabel = c?.probation
                    ? `PROBATION (${c.probation})`
                    : c?.fault_reason
                    ? `${c.state} (${c.fault_reason})`
                    : c?.state || "HEALTHY";

                  const spotTint =
                    tag === "OBSERVED"
                      ? "rgba(46, 160, 67, 0.12)"
                      : tag === "INFERRED"
                      ? "rgba(210, 153, 34, 0.14)"
                      : "rgba(248, 81, 73, 0.14)";

                  return (
                    <SpotlightCard
                      key={mod}
                      spotlightColor={spotTint}
                      style={{
                        padding: "13px 15px",
                        borderLeft: `4px solid ${borderColor}`,
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <div>
                          <div style={{ fontWeight: 600, fontSize: 14 }}>{meta.label}</div>
                          <div style={{ fontSize: 11, color: "#8b949e" }}>{meta.spec}</div>
                        </div>
                        <span
                          className="mono"
                          style={{
                            fontSize: 11,
                            fontWeight: 600,
                            padding: "2px 8px",
                            borderRadius: 4,
                            color: borderColor,
                            background: pillBg,
                            border: `1px solid ${borderColor}66`,
                          }}
                        >
                          {tag}
                        </span>
                      </div>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginTop: 10,
                          fontSize: 13,
                          color: "#8b949e",
                        }}
                      >
                        <span>{meta.primary_feature}</span>
                        <span className="mono" style={{ color: "#e6edf3" }}>
                          {tag === "OBSERVED" ? (
                            <AnimatedNumber value={c?.value} decimals={3} suffix={` ${meta.unit}`} />
                          ) : (
                            valText
                          )}
                        </span>
                      </div>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginTop: 4,
                          fontSize: 12,
                          color: "#8b949e",
                        }}
                      >
                        <span>State / Reliability</span>
                        <span className="mono">
                          {stateLabel} · {Math.round((c?.reliability ?? 1) * 100)}%
                        </span>
                      </div>
                    </SpotlightCard>
                  );
                })}
              </div>

              {/* Telemetry Replay Chart */}
              <div className="sf-card" style={{ padding: 16, marginBottom: 14 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: 10,
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: 14, display: "flex", alignItems: "center", gap: 8 }}>
                    <Activity size={15} color="#58a6ff" />
                    Telemetry Replay — {exp.modality_meta[chartMod]?.label} (
                    {exp.modality_meta[chartMod]?.primary_feature})
                  </div>
                  <select
                    className="sf-select"
                    aria-label="Chart Modality"
                    value={chartMod}
                    onChange={(e) => setChartMod(e.target.value)}
                  >
                    {exp.modalities.map((m) => (
                      <option key={m} value={m}>
                        {exp.modality_meta[m].label}
                      </option>
                    ))}
                  </select>
                </div>

                <div style={{ width: "100%", height: 270 }}>
                  <ResponsiveContainer>
                    <ComposedChart data={chartData} margin={{ top: 14, right: 16, left: 0, bottom: 8 }}>
                      <CartesianGrid stroke="#262c36" strokeDasharray="3 3" />
                      <XAxis dataKey="x" stroke="#8b949e" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8b949e" tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
                      <Tooltip
                        contentStyle={{
                          background: "#161b22",
                          border: "1px solid #262c36",
                          borderRadius: 6,
                          color: "#e6edf3",
                          fontSize: 12,
                        }}
                      />
                      {unavailSpans.map(([s, e], idx) => (
                        <ReferenceArea
                          key={idx}
                          x1={s - 0.3}
                          x2={e + 0.3}
                          fill="#f85149"
                          fillOpacity={0.14}
                          stroke="#f85149"
                          strokeOpacity={0.5}
                          label={{ value: "UNAVAILABLE", position: "insideTop", fill: "#f85149", fontSize: 10 }}
                        />
                      ))}
                      <Area
                        type="monotone"
                        dataKey="band"
                        stroke="none"
                        fill="#d29922"
                        fillOpacity={0.18}
                        name="90% Conformal Band"
                        isAnimationActive={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="observed"
                        stroke="#2ea043"
                        strokeWidth={2.5}
                        dot={{ r: 3.5, fill: "#2ea043" }}
                        name="OBSERVED"
                        connectNulls={false}
                        isAnimationActive={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="inferred"
                        stroke="#d29922"
                        strokeWidth={2.5}
                        strokeDasharray="6 4"
                        dot={{ r: 4, fill: "#d29922" }}
                        name="INFERRED (Median)"
                        connectNulls={false}
                        isAnimationActive={false}
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Live Broken Sensor Oscilloscope */}
              {wfData && (
                <div className="sf-card" style={{ padding: 16 }}>
                  <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 8 }}>
                    What the Broken Sensor Sent — {exp.modality_meta[wfMod]?.label} (
                    <span className="mono" style={{ color: "#f85149" }}>
                      {faultMode}
                    </span>
                    )
                  </div>
                  <div style={{ width: "100%", height: 150 }}>
                    <ResponsiveContainer>
                      <LineChart data={wfData} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}>
                        <CartesianGrid stroke="#262c36" strokeDasharray="3 3" />
                        <XAxis dataKey="i" hide />
                        <YAxis stroke="#8b949e" tick={{ fontSize: 10 }} domain={["auto", "auto"]} />
                        <Line
                          type="monotone"
                          dataKey="clean"
                          stroke="#2ea043"
                          strokeWidth={1.5}
                          strokeDasharray="3 3"
                          dot={false}
                          isAnimationActive={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="actual"
                          stroke="#f85149"
                          strokeWidth={2}
                          dot={false}
                          isAnimationActive={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </div>

            {/* Right Column */}
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="sf-card" style={{ padding: 16 }}>
                <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 12, paddingBottom: 8, borderBottom: "1px solid #262c36" }}>
                  Break-it Control Board
                </div>
                <label style={{ display: "block", fontSize: 12, color: "#8b949e", marginBottom: 6 }}>
                  Injected Fault Mode
                </label>
                <select
                  className="sf-select"
                  style={{ width: "100%", marginBottom: 14 }}
                  value={faultMode}
                  onChange={(e) => setFaultMode(e.target.value)}
                >
                  {FAULT_MODES.map((fm) => (
                    <option key={fm} value={fm}>
                      {fm}
                    </option>
                  ))}
                </select>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  {exp.modalities.map((mod) => {
                    const isOn = Boolean(killed[mod]);
                    return (
                      <div
                        key={mod}
                        onClick={() => handleToggleKill(mod)}
                        style={{ display: "flex", alignItems: "center", gap: 10, cursor: "pointer" }}
                      >
                        <div className={`sf-switch ${isOn ? "on" : ""}`}>
                          <div className="sf-switch-knob" />
                        </div>
                        <span style={{ fontSize: 13 }}>Kill {exp.modality_meta[mod].label}</span>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="sf-card" style={{ padding: 16 }}>
                <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 12, paddingBottom: 8, borderBottom: "1px solid #262c36" }}>
                  Machine State &amp; Safe Action Advice
                </div>
                <div
                  style={{
                    background: "#1c2128",
                    border: "1px solid #262c36",
                    borderLeft: `4px solid ${adviceColor}`,
                    borderRadius: 8,
                    padding: "12px 14px",
                    marginBottom: 12,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 8, fontWeight: 700, fontSize: 15 }}>
                    {adviceAction === "Continue" ? (
                      <CheckCircle2 size={17} color="#2ea043" />
                    ) : adviceAction === "Inspect" ? (
                      <AlertTriangle size={17} color="#d29922" />
                    ) : (
                      <ShieldAlert size={17} color="#f85149" />
                    )}
                    Advice: {adviceAction}
                  </div>
                  <div style={{ fontSize: 12, color: "#8b949e", marginTop: 4 }}>{latest?.advice?.reason}</div>
                </div>

                {/* Sensor Redundancy Bar */}
                <div style={{ marginBottom: 12 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "#8b949e", marginBottom: 5 }}>
                    <span>Sensor Redundancy</span>
                    <span className="mono" style={{ color: "#e6edf3" }}>
                      {healthyCount}/{totalMods} healthy
                    </span>
                  </div>
                  <div style={{ height: 6, background: "#262c36", borderRadius: 4, overflow: "hidden" }}>
                    <div
                      style={{
                        width: `${(healthyCount / totalMods) * 100}%`,
                        height: "100%",
                        background: healthyCount >= 3 ? "#2ea043" : healthyCount === 2 ? "#d29922" : "#f85149",
                        transition: "width 0.25s ease",
                      }}
                    />
                  </div>
                </div>

                {/* Live Class Probabilities */}
                {latest?.probs && (
                  <div style={{ marginBottom: 10 }}>
                    <div style={{ fontSize: 12, color: "#8b949e", marginBottom: 6 }}>Fault Class Probabilities</div>
                    {Object.entries(latest.probs).map(([cls, p]) => (
                      <div key={cls} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                        <span style={{ width: 76, fontSize: 12, color: cls === latest.prediction ? "#e6edf3" : "#8b949e" }}>
                          {cls}
                        </span>
                        <div style={{ flex: 1, height: 6, background: "#262c36", borderRadius: 4, overflow: "hidden" }}>
                          <div
                            style={{
                              width: `${Math.round(p * 100)}%`,
                              height: "100%",
                              background: cls === "Normal" ? "#2ea043" : "#58a6ff",
                              transition: "width 0.25s ease",
                            }}
                          />
                        </div>
                        <span className="mono" style={{ width: 38, textAlign: "right", fontSize: 11, color: "#8b949e" }}>
                          {Math.round(p * 100)}%
                        </span>
                      </div>
                    ))}
                  </div>
                )}

                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, color: "#8b949e" }}>
                  <span>Abstention</span>
                  <span className="mono" style={{ color: latest?.abstain ? "#f85149" : "#e6edf3" }}>
                    {latest?.abstain ? `YES — ${latest.abstain_reason}` : "NO"}
                  </span>
                </div>
              </div>

              <div className="sf-card" style={{ padding: 16 }}>
                <div
                  style={{
                    fontWeight: 600,
                    fontSize: 14,
                    marginBottom: 10,
                    paddingBottom: 8,
                    borderBottom: "1px solid #262c36",
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                  }}
                >
                  <Wrench size={14} color="#8b949e" />
                  Repair Priority (Calibration-Estimated)
                </div>
                {latest?.repair_priority?.length ? (
                  latest.repair_priority.map((item) => (
                    <div
                      key={item.modality}
                      style={{ display: "flex", justifyContent: "space-between", fontSize: 13, padding: "6px 0" }}
                    >
                      <span>
                        #{item.rank} Restore {item.modality}
                      </span>
                      <span className="mono" style={{ color: "#58a6ff" }}>
                        −{item.uncertainty_reduction} norm width
                      </span>
                    </div>
                  ))
                ) : (
                  <div style={{ fontSize: 13, color: "#8b949e" }}>All sensors healthy — no repair needed.</div>
                )}
              </div>
            </div>
          </div>

          {/* Bottom Data Room Tabs */}
          <div className="sf-card" style={{ marginTop: 18, padding: 16 }}>
            <div style={{ display: "flex", gap: 20, borderBottom: "1px solid #262c36", marginBottom: 14 }}>
              {[
                ["proof", "Proof & Calibration"],
                ["receipt", "Trust Receipt (JSON)"],
                ["events", "Event Log"],
              ].map(([id, label]) => (
                <button
                  key={id}
                  onClick={() => setActiveTab(id)}
                  style={{
                    position: "relative",
                    background: "none",
                    border: "none",
                    color: activeTab === id ? "#58a6ff" : "#8b949e",
                    padding: "6px 4px 10px",
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: "pointer",
                  }}
                >
                  {label}
                  {activeTab === id && (
                    <motion.div
                      layoutId="sf-tab-pill"
                      transition={{ type: "spring", stiffness: 420, damping: 32 }}
                      style={{
                        position: "absolute",
                        left: 0,
                        right: 0,
                        bottom: -1,
                        height: 2,
                        background: "#58a6ff",
                      }}
                    />
                  )}
                </button>
              ))}
            </div>

            {activeTab === "proof" && (
              <div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12, marginBottom: 14 }}>
                  <div style={{ background: "#1c2128", padding: 12, borderRadius: 6, border: "1px solid #262c36" }}>
                    <div style={{ fontSize: 12, color: "#8b949e" }}>90% Conformal Coverage</div>
                    <div className="mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>
                      {(exp.proof.overall_coverage * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div style={{ background: "#1c2128", padding: 12, borderRadius: 6, border: "1px solid #262c36" }}>
                    <div style={{ fontSize: 12, color: "#8b949e" }}>All-Sensors Macro F1</div>
                    <div className="mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>
                      {exp.proof.all_sensors_f1.toFixed(3)}
                    </div>
                  </div>
                  <div style={{ background: "#1c2128", padding: 12, borderRadius: 6, border: "1px solid #262c36" }}>
                    <div style={{ fontSize: 12, color: "#8b949e" }}>Temp-Only F1 (Leakage Check)</div>
                    <div className="mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>
                      {exp.proof.temp_only_f1.toFixed(3)}
                    </div>
                  </div>
                  {exp.proof.extra_metric && (
                    <div style={{ background: "#1c2128", padding: 12, borderRadius: 6, border: "1px solid #262c36" }}>
                      <div style={{ fontSize: 12, color: "#8b949e" }}>{exp.proof.extra_metric.label}</div>
                      <div className="mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 4 }}>
                        {exp.proof.extra_metric.value.toFixed(3)}
                      </div>
                    </div>
                  )}
                </div>

                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                  <thead>
                    <tr style={{ borderBottom: "1px solid #262c36", color: "#8b949e", textAlign: "left" }}>
                      <th style={{ padding: "8px 10px" }}>Outage</th>
                      <th style={{ padding: "8px 10px" }}>Mean nMAE</th>
                      <th style={{ padding: "8px 10px" }}>Recon nMAE</th>
                      <th style={{ padding: "8px 10px" }}>90% Coverage</th>
                      <th style={{ padding: "8px 10px" }}>Mean-Fill F1</th>
                      <th style={{ padding: "8px 10px" }}>Recon F1</th>
                    </tr>
                  </thead>
                  <tbody>
                    {exp.proof.rows.map((r) => (
                      <tr key={r.modality} style={{ borderBottom: "1px solid #262c36" }}>
                        <td style={{ padding: "8px 10px", fontWeight: 600 }}>{r.modality}</td>
                        <td className="mono" style={{ padding: "8px 10px" }}>{r.mean_nmae}</td>
                        <td className="mono" style={{ padding: "8px 10px" }}>{r.recon_nmae}</td>
                        <td className="mono" style={{ padding: "8px 10px" }}>{(r.coverage_90 * 100).toFixed(1)}%</td>
                        <td className="mono" style={{ padding: "8px 10px" }}>{r.mean_fill_f1}</td>
                        <td className="mono" style={{ padding: "8px 10px" }}>{r.recon_f1}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {activeTab === "receipt" && (
              <div>
                <div style={{ display: "flex", gap: 10, marginBottom: 12 }}>
                  <button
                    className="sf-btn"
                    onClick={() => {
                      navigator.clipboard?.writeText(JSON.stringify(latest?.receipt, null, 2));
                      setCopied(true);
                      setTimeout(() => setCopied(false), 1500);
                    }}
                  >
                    <Copy size={14} /> {copied ? "Copied!" : "Copy JSON"}
                  </button>
                  <button
                    className="sf-btn"
                    onClick={() => {
                      const blob = new Blob([JSON.stringify(latest?.receipt, null, 2)], { type: "application/json" });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = `trust_receipt_w${latest?.window_idx ?? 0}.json`;
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                  >
                    <Download size={14} /> Download Trust Receipt JSON
                  </button>
                </div>
                <pre
                  className="mono"
                  style={{
                    background: "#0f1117",
                    border: "1px solid #262c36",
                    borderRadius: 6,
                    padding: 14,
                    fontSize: 12,
                    maxHeight: 320,
                    overflow: "auto",
                    margin: 0,
                  }}
                >
                  {JSON.stringify(latest?.receipt, null, 2)}
                </pre>
              </div>
            )}

            {activeTab === "events" && (
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid #262c36", color: "#8b949e", textAlign: "left" }}>
                    <th style={{ padding: "8px 10px" }}>Step</th>
                    <th style={{ padding: "8px 10px" }}>Window</th>
                    <th style={{ padding: "8px 10px" }}>Prediction</th>
                    <th style={{ padding: "8px 10px" }}>Confidence</th>
                    <th style={{ padding: "8px 10px" }}>Advice</th>
                    <th style={{ padding: "8px 10px" }}>Vib State</th>
                    <th style={{ padding: "8px 10px" }}>Latency</th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((ev) => (
                    <tr key={ev.seq} style={{ borderBottom: "1px solid #262c36" }}>
                      <td className="mono" style={{ padding: "7px 10px" }}>{ev.seq}</td>
                      <td className="mono" style={{ padding: "7px 10px" }}>{ev.window_idx}</td>
                      <td style={{ padding: "7px 10px", fontWeight: 600 }}>{ev.prediction}</td>
                      <td className="mono" style={{ padding: "7px 10px" }}>{ev.confidence}</td>
                      <td style={{ padding: "7px 10px" }}>{ev.advice}</td>
                      <td className="mono" style={{ padding: "7px 10px" }}>{ev.vib_state}</td>
                      <td className="mono" style={{ padding: "7px 10px" }}>{ev.latency}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* Common Queries (10 Plain-English Q&As) Slide-Over Drawer */}
      {faqOpen && (
        <div className="sf-drawer-backdrop" onClick={() => setFaqOpen(false)}>
          <div className="sf-drawer" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 17, fontWeight: 700 }}>
                <BookOpen size={18} color="#58a6ff" />
                Common Queries (10 Key Questions)
              </div>
              <button className="sf-btn" onClick={() => setFaqOpen(false)}>
                <X size={15} /> Close
              </button>
            </div>

            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
              {["All", "Core Idea", "Safety", "Uncertainty", "Data & Leakage"].map((cat) => (
                <button
                  key={cat}
                  className={`sf-btn ${faqFilter === cat ? "sf-btn-primary" : ""}`}
                  style={{ padding: "5px 10px", fontSize: 12 }}
                  onClick={() => setFaqFilter(cat)}
                >
                  {cat}
                </button>
              ))}
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {filteredFaqs.map((item) => (
                <div
                  key={item.id}
                  style={{
                    background: "#1c2128",
                    border: "1px solid #262c36",
                    borderRadius: 8,
                    padding: "12px 14px",
                  }}
                >
                  <div className="mono" style={{ fontSize: 10, color: "#58a6ff", marginBottom: 4 }}>
                    Q{item.id} · {item.category.toUpperCase()}
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 6 }}>{item.q}</div>
                  <div style={{ fontSize: 13, color: "#8b949e", lineHeight: 1.55 }}>{item.a}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
