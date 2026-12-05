import React from "react";
import { motion } from "framer-motion";

export default function PipelineStrip({
  healthyCount = 4,
  totalMods = 4,
  abstain = false,
  adviceAction = "Continue",
  activePulse = false,
}) {
  const hasOutage = healthyCount < totalMods;
  const nodes = [
    { label: "1s Window", sub: "22 features", color: "#2ea043" },
    {
      label: "Health Monitor",
      sub: hasOutage ? `${totalMods - healthyCount} faulted` : "All clear",
      color: hasOutage ? "#d29922" : "#2ea043",
    },
    {
      label: "CQR Reconstructor",
      sub: abstain ? "Unavailable" : hasOutage ? "90% bounds" : "Standby",
      color: abstain ? "#f85149" : hasOutage ? "#d29922" : "#58a6ff",
    },
    {
      label: "Abstention Gate",
      sub: abstain ? "Abstained" : "Supported",
      color: abstain ? "#f85149" : "#2ea043",
    },
    {
      label: "Advice Engine",
      sub: adviceAction,
      color: adviceAction === "Continue" ? "#2ea043" : adviceAction === "Inspect" ? "#d29922" : "#f85149",
    },
  ];

  return (
    <div
      className="sf-card"
      style={{
        padding: "10px 16px",
        marginBottom: 14,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 8,
        overflowX: "auto",
      }}
    >
      {nodes.map((node, idx) => (
        <React.Fragment key={node.label}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: node.color,
                boxShadow: `0 0 8px ${node.color}88`,
              }}
            />
            <div>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#e6edf3" }}>{node.label}</div>
              <div className="mono" style={{ fontSize: 10, color: "#8b949e" }}>
                {node.sub}
              </div>
            </div>
          </div>

          {idx < nodes.length - 1 && (
            <div
              style={{
                flex: 1,
                minWidth: 24,
                height: 2,
                background: "#262c36",
                position: "relative",
                overflow: "hidden",
                borderRadius: 2,
              }}
            >
              <motion.div
                animate={{ x: ["-100%", "200%"] }}
                transition={{
                  repeat: Infinity,
                  duration: activePulse ? 1.1 : 2.6,
                  ease: "linear",
                  delay: idx * 0.18,
                }}
                style={{
                  width: "40%",
                  height: "100%",
                  background: `linear-gradient(90deg, transparent, ${node.color}, transparent)`,
                }}
              />
            </div>
          )}
        </React.Fragment>
      ))}
    </div>
  );
}
