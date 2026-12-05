export const COMMON_QUERIES = [
  {
    id: 1,
    category: "Core Idea",
    q: "What problem does SenseFusion solve in plain words?",
    a: "When an industrial machine sensor dies, freezes, or drifts, normal AI dashboards either crash or silently invent a number and pretend it's real. SenseFusion detects the sensor fault, estimates what the missing sensor would have shown using the remaining healthy sensors, puts an honest 90% uncertainty band around that guess, and NEVER tags a guess as a real measurement.",
  },
  {
    id: 2,
    category: "Core Idea",
    q: "Why reconstruct 1-second physical features instead of raw 25.6 kHz waveforms?",
    a: "Aligning raw 25.6 kHz vibration and 51.2 kHz sound waves phase-by-phase across different sensors is brittle and slow. Summarizing each 1-second window into 22 physical features (RMS, kurtosis, crest factor, spectral centroid, temperature slope, current THD) keeps inference under ~25 ms on a CPU while preserving full diagnostic accuracy.",
  },
  {
    id: 3,
    category: "Safety",
    q: "How do you guarantee a guess is never shown as a real measurement?",
    a: "Every single number carries a provenance tag: OBSERVED (solid green), INFERRED (dashed amber + shaded band), or UNAVAILABLE (red). The reconstructor can only emit INFERRED or UNAVAILABLE, and our automated Trust Receipt gate verifies inferred_tagged_observed === 0 on every run.",
  },
  {
    id: 4,
    category: "Safety",
    q: "How do you avoid mistaking a broken bearing for a broken sensor?",
    a: "A real bearing crack (BPFI/BPFO) increases vibration energy, which is valid physics—not a sensor fault. SensorHealthMonitor calibrates on BOTH healthy and faulted machine recordings, then checks sensor-specific failure invariants: zero-energy dropout, zero-diff flatline, >=32-sample zero bursts, rail clipping, excessive noise, and per-channel DC drift.",
  },
  {
    id: 5,
    category: "Uncertainty",
    q: "What is the shaded 90% Conformal Band on the chart?",
    a: "It comes from Split Conformalized Quantile Regression (CQR). We train 5% and 95% quantile regressors on training data, then measure their errors on a separate calibration split to shift the bounds so that ~90% of true unseen values fall inside [lower, upper]—no Gaussian assumptions required.",
  },
  {
    id: 6,
    category: "Safety",
    q: "When does SenseFusion refuse to answer (Abstention)?",
    a: "If fewer than 2 healthy sensors remain, if sensor reliability drops below 40%, or if the conformal uncertainty band grows wider than the calibration threshold, SenseFusion refuses to guess, marks the signal UNAVAILABLE, and advises 'Stop and check'.",
  },
  {
    id: 7,
    category: "Safety",
    q: "What is Probation when a sensor comes back online?",
    a: "A loose cable or intermittent network drop can look healthy for 1 second and fail again. Returning sensors enter PROBATION and must pass 3 consecutive healthy 1-second windows (1/3 → 2/3 → 3/3) before SenseFusion trusts them as OBSERVED again.",
  },
  {
    id: 8,
    category: "Core Idea",
    q: "How does Repair Priority decide which sensor to fix first?",
    a: "For every failed sensor, SenseFusion looks up the calibration-estimated uncertainty width with and without that sensor, then ranks repairs by whichever sensor shrinks total uncertainty the most.",
  },
  {
    id: 9,
    category: "Data & Leakage",
    q: "Why do you split contiguous time blocks with gaps instead of random shuffling?",
    a: "Adjacent 1-second windows in a motor recording are nearly identical. Random row splitting leaks near-duplicate neighbors from train into test. Splitting contiguous time blocks [train | gap | cal | gap | val | gap | test] with >= 2-second guard gaps prevents temporal leakage.",
  },
  {
    id: 10,
    category: "Data & Leakage",
    q: "Why do you expose 'Temp-Only F1' on the Proof tab?",
    a: "In small lab datasets where each condition is one continuous recording, slow temperature drift can act like a recording ID shortcut. Reporting Temp-Only F1 alongside our full model and Leave-One-Load-Out (4 Nm) keeps the evaluation 100% honest.",
  },
];
