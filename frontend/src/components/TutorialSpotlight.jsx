import React, { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronRight, StepForward, X } from "lucide-react";

const STEP_TARGET = {
  1: "sensor-grid",
  2: "kill-board",
  3: "telemetry-chart",
  4: "kill-board",
  5: "step-btn",
  6: "sensor-grid",
};

export default function TutorialSpotlight({
  step,
  totalMods,
  onNext,
  onClose,
  onBreakVibration,
  onStepForward,
}) {
  const [rect, setRect] = useState(null);

  useEffect(() => {
    if (step == null) {
      setRect(null);
      return undefined;
    }
    const update = () => {
      const targetId = STEP_TARGET[step];
      const el = document.querySelector(`[data-tour="${targetId}"]`);
      if (!el) return;
      const r = el.getBoundingClientRect();
      setRect({
        top: r.top,
        left: r.left,
        width: r.width,
        height: r.height,
        right: r.right,
        bottom: r.bottom,
      });
    };
    const t = setTimeout(update, 60);
    window.addEventListener("resize", update);
    window.addEventListener("scroll", update, true);
    return () => {
      clearTimeout(t);
      window.removeEventListener("resize", update);
      window.removeEventListener("scroll", update, true);
    };
  }, [step]);

  if (step == null || !rect) return null;

  // Smart popover placement near the highlighted element, clamped within viewport
  const popWidth = 360;
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  let popLeft = rect.left;
  let popTop = rect.bottom + 14;

  if (rect.left > vw * 0.5) {
    popLeft = Math.max(16, rect.left - popWidth - 18);
    popTop = Math.min(vh - 210, Math.max(16, rect.top));
  } else if (popTop + 190 > vh) {
    popTop = Math.max(16, rect.top - 180);
  }
  popLeft = Math.min(vw - popWidth - 16, Math.max(16, popLeft));

  return (
    <AnimatePresence>
      {/* Dimmed backdrop with bright cutout around the focused element (click-through!) */}
      <motion.div
        key={`spot-${step}`}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        style={{
          position: "fixed",
          top: rect.top - 6,
          left: rect.left - 6,
          width: rect.width + 12,
          height: rect.height + 12,
          borderRadius: 10,
          border: "2px solid #58a6ff",
          boxShadow: "0 0 0 9999px rgba(8, 10, 15, 0.74), 0 0 28px rgba(88, 166, 255, 0.35)",
          pointerEvents: "none",
          zIndex: 65,
          transition: "all 0.28s cubic-bezier(0.22, 1, 0.36, 1)",
        }}
      />

      {/* Floating interactive popover right next to the highlighted element */}
      <motion.div
        key={`pop-${step}`}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 6 }}
        transition={{ duration: 0.2 }}
        className="sf-card"
        style={{
          position: "fixed",
          top: popTop,
          left: popLeft,
          width: popWidth,
          padding: "15px 17px",
          zIndex: 70,
          border: "1px solid #58a6ff",
          boxShadow: "0 14px 36px rgba(0, 0, 0, 0.55)",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
          <span className="mono" style={{ fontSize: 11, color: "#58a6ff", fontWeight: 600 }}>
            TUTORIAL · STEP {Math.min(step, 5)} OF 5
          </span>
          <button
            onClick={onClose}
            aria-label="Close tutorial"
            style={{ background: "none", border: "none", color: "#8b949e", cursor: "pointer", padding: 2 }}
          >
            <X size={15} />
          </button>
        </div>

        <div style={{ fontSize: 13, lineHeight: 1.5, color: "#e6edf3", marginBottom: 12 }}>
          {step === 1 && (
            <>
              <strong>Normal Operation:</strong> All {totalMods} sensors are green (<code>OBSERVED</code>) and
              Advice says <code>Continue</code>. Click <strong>Next</strong> to break a sensor.
            </>
          )}
          {step === 2 && (
            <>
              <strong>Break a Sensor:</strong> Click <strong>Kill Vibration</strong> right inside the highlighted
              board (or click <em>Break it for me</em> below).
            </>
          )}
          {step === 3 && (
            <>
              <strong>Cross-Modal Inference:</strong> Vibration is now amber (<code>INFERRED</code>) with a 90%
              conformal uncertainty band estimated from the healthy sensors.
            </>
          )}
          {step === 4 && (
            <>
              <strong>Restore the Sensor:</strong> Flip <strong>Kill Vibration</strong> back OFF to reconnect the
              sensor.
            </>
          )}
          {step === 5 && (
            <>
              <strong>Self-Healing Probation:</strong> Vibration is in <code>PROBATION</code>, not green yet! Click{" "}
              <strong>Step +1 s</strong> 3 times to verify 3 stable seconds before trusting it again.
            </>
          )}
          {step === 6 && (
            <>
              <strong>Tutorial Complete!</strong> Vibration passed 3/3 healthy windows and returned to{" "}
              <code>OBSERVED</code>.
            </>
          )}
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
          {step === 1 && (
            <button className="sf-btn sf-btn-primary" onClick={() => onNext(2)}>
              Next <ChevronRight size={14} />
            </button>
          )}
          {step === 2 && (
            <button className="sf-btn sf-btn-primary" onClick={onBreakVibration}>
              Break it for me
            </button>
          )}
          {step === 3 && (
            <button className="sf-btn sf-btn-primary" onClick={() => onNext(4)}>
              Next <ChevronRight size={14} />
            </button>
          )}
          {step === 4 && (
            <button className="sf-btn sf-btn-primary" onClick={onBreakVibration}>
              Restore for me
            </button>
          )}
          {step === 5 && (
            <button className="sf-btn sf-btn-primary" onClick={onStepForward}>
              <StepForward size={14} /> Step +1 s
            </button>
          )}
          <button className="sf-btn" onClick={onClose}>
            {step === 6 ? "Done" : "Close"}
          </button>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}
