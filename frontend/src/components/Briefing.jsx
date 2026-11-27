import { useEffect, useState } from "react";

const LINES = (n) => ["> INCOMING TRANSMISSION", "> AGENT VERIFIED", `> ${n} MISSION${n === 1 ? "" : "S"} ASSIGNED`, "> NO FIXED CLOCK. COMPLETE WHEN READY."];

export default function Briefing({ count, onAccept }) {
  const [shown, setShown] = useState("");
  const text = LINES(count).join("\n");
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return setShown(text);
    let i = 0;
    const id = setInterval(() => {
      i += 1;
      setShown(text.slice(0, i));
      if (i >= text.length) clearInterval(id);
    }, 28);
    return () => clearInterval(id);
  }, [text]);
  return (
    <div className="briefing" role="dialog" aria-label="Mission briefing">
      <div className="scan" />
      <pre>{shown}<span className="cursor">█</span></pre>
      <button className="primary" onClick={onAccept}>ACCEPT MISSIONS</button>
    </div>
  );
}
