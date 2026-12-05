import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Copy,
  Download,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
  StepForward,
  Wrench,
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

const FAULT_MODES = ["dropout", "flatline", "noise", "clipping", "drift", "packet_loss"];

function SenseLogo({ animated = false, size = 38 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 44 44" fill="none">
      <rect
        x="1.5"
        y="1.5"
        width="41"
        height="41"
        rx="10"
        fill="#161b22"
        stroke="#262c36"
        strokeWidth="1.5"
      />
      {animated && (
        <circle
          cx="22"
          cy="22"
          r="16"
          stroke="#58a6ff"
          strokeOpacity="0.25"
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
  const [activeTab, setActiveTab] = useState("proof");
  const [history, setHistory] = useState([]);
  const [events, setEvents] = useState([]);
  const [latest, setLatest] = useState(null);
  const [copied, setCopied] = useState(false);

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
        const wait = Math.max(0, 950 - (Date.now() - tStart));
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

  // Seed 4 initial windows whenever experiment or condition changes
  useEffect(() => {
    if (!exp) return;
    setPlaying(false);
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

  // Smooth streaming loop
  useEffect(() => {
    if (!playing || !exp) return undefined;
    const id = setInterval(() => {
      evalStep();
    }, 750);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, expId, cid, faultMode, killed, Boolean(exp)]);

  const handleToggleKill = (mod) => {
    const nextKilled = { ...killed, [mod]: !killed[mod] };
    setKilled(nextKilled);
    evalStep({ overrideKilled: nextKilled });
  };

  const handleRunDemo = async () => {
    setPlaying(false);
    stateRef.current = { winIdx: 0, seqIdx: 0, trackerState: {}, trackerStreaks: {} };
    setHistory([]);
    setEvents([]);
    for (let k = 0; k < 8; k += 1) {
      const demoKill = {
        vibration: k >= 2 && k <= 3,
        acoustic: false,
        temperature: false,
        current: false,
      };
      setKilled(demoKill);
      await evalStep({ overrideKilled: demoKill, resetFirst: k === 0 });
    }
    setKilled({ vibration: false, acoustic: false, temperature: false, current: false });
  };

  const handleReset = async () => {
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

  // Group contiguous UNAVAILABLE spans for clean red ReferenceArea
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

  const adviceAction = latest?.advice?.action || "Continue";
  const adviceColor =
    adviceAction === "Continue" ? "#2ea043" : adviceAction === "Inspect" ? "#d29922" : "#f85149";

  return (
    <>
      {/* Branded Splash Screen with Animated Logo & Motto */}
      <div className={`sf-splash ${!splashVisible ? "hidden" : ""}`}>
        <SenseLogo animated size={72} />
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: 28, fontWeight: 700, letterSpacing: "-0.02em" }}>SenseFusion</div>
          <div style={{ fontSize: 15, color: "#8b949e", marginTop: 6, maxWidth: 460 }}>
            &ldquo;When a sensor fails, never present a guess as a measurement.&rdquo;
          </div>
        </div>
        <div className="mono" style={{ fontSize: 12, color: "#58a6ff", marginTop: 8 }}>
          CALIBRATING CONFORMAL MODELS ON KAIST DATASET...
        </div>
      </div>

      {exp && (
        <div className="sf-shell">
          {/* Header Bar */}
          <div
            className="sf-card"
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "12px 18px",
              marginBottom: 16,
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

            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <span
                className="mono"
                style={{
                  fontSize: 11,
                  padding: "4px 9px",
                  borderRadius: 4,
                  color: "#2ea043",
                  background: "rgba(46,160,67,0.12)",
                  border: "1px solid rgba(46,160,67,0.4)",
                }}
              >
                ● CPU {latest?.latency_ms ?? 0} ms
              </span>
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

            <button className="sf-btn sf-btn-primary" onClick={handleRunDemo}>
              <Zap size={14} /> Run demo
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
          </div>

          {/* Main 2-Column Workspace */}
          <div style={{ display: "grid", gridTemplateColumns: "1.85fr 1.15fr", gap: 18 }}>
            {/* Left: Sensor Cards + Telemetry Replay + Oscilloscope */}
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

                  return (
                    <div
                      key={mod}
                      className="sf-card"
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
                          {valText}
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
                    </div>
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

            {/* Right: Break-it Control Board, Advice, Repair Priority */}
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

                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, color: "#8b949e", marginBottom: 6 }}>
                  <span>Predicted State</span>
                  <span className="mono" style={{ color: "#e6edf3" }}>
                    {latest?.prediction} ({Math.round((latest?.confidence || 0) * 100)}%)
                  </span>
                </div>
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
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 13,
                        padding: "6px 0",
                      }}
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
                    background: "none",
                    border: "none",
                    borderBottom: activeTab === id ? "2px solid #58a6ff" : "2px solid transparent",
                    color: activeTab === id ? "#58a6ff" : "#8b949e",
                    padding: "6px 2px 10px",
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: "pointer",
                  }}
                >
                  {label}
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
    </>
  );
}
