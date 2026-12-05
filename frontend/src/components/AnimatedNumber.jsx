import React, { useEffect, useRef, useState } from "react";

export default function AnimatedNumber({ value, decimals = 3, suffix = "" }) {
  const [display, setDisplay] = useState(value ?? 0);
  const prevRef = useRef(value ?? 0);

  useEffect(() => {
    if (value == null || Number.isNaN(Number(value))) return undefined;
    const from = Number(prevRef.current);
    const to = Number(value);
    prevRef.current = to;
    if (Math.abs(to - from) < 1e-6) {
      setDisplay(to);
      return undefined;
    }
    const start = performance.now();
    const duration = 320;
    let raf = 0;
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(from + (to - from) * eased);
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  if (value == null || Number.isNaN(Number(value))) return <span>—</span>;
  return (
    <span className="mono">
      {Number(display).toFixed(decimals)}
      {suffix}
    </span>
  );
}
