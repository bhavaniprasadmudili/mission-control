import { useRef, useState } from "react";

const HOLD_MS = 600;

/** Hold-to-complete: press and hold 0.6s. Enter/Space also works for keyboard users. */
export default function HoldButton({ onComplete, label = "HOLD TO COMPLETE", disabled }) {
  const [p, setP] = useState(0);
  const raf = useRef(0);
  const start = useRef(0);

  const tick = () => {
    const v = Math.min(1, (performance.now() - start.current) / HOLD_MS);
    setP(v);
    if (v >= 1) {
      navigator.vibrate?.([30, 40, 60]);
      setP(0);
      onComplete();
    } else raf.current = requestAnimationFrame(tick);
  };
  const down = () => {
    if (disabled) return;
    start.current = performance.now();
    raf.current = requestAnimationFrame(tick);
  };
  const up = () => {
    cancelAnimationFrame(raf.current);
    setP(0);
  };

  return (
    <button
      className="hold"
      disabled={disabled}
      onPointerDown={down}
      onPointerUp={up}
      onPointerLeave={up}
      onPointerCancel={up}
      onContextMenu={(e) => e.preventDefault()}
      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && !e.repeat && (e.preventDefault(), onComplete())}
      style={{ "--p": p }}
    >
      <span className="hold-fill" />
      <span className="hold-label">{p > 0 ? `${Math.round(p * 100)}%` : label}</span>
    </button>
  );
}
