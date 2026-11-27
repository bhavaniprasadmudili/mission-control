import { useState } from "react";
import { api } from "../api";
import { enablePush, isIOS, isStandalone } from "../lib";

export default function Settings({ prefs, reloadMe, onLogout }) {
  const [msg, setMsg] = useState("");
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState("");
  const [p, setP] = useState({ ...prefs, busyText: prefs.busy.map((b) => b.join("-")).join(", ") });

  const wrap = (name, fn) => async () => {
    setBusy(name); setMsg("");
    try { setMsg(await fn()); } catch (e) { setMsg(e.message); } finally { setBusy(""); }
  };

  const savePrefs = wrap("prefs", async () => {
    const busy = p.busyText.split(",").map((s) => s.trim()).filter(Boolean).map((s) => s.split("-").map((x) => x.trim()));
    await api.savePrefs({ timezone: p.timezone, busy, max_minutes_per_day: Number(p.max_minutes_per_day) });
    await reloadMe();
    return "Preferences saved.";
  });

  return (
    <section className="stack">
      <article className="card">
        <div className="card-top"><span>▸ NOTIFICATIONS</span></div>
        {isIOS() && !isStandalone() && <p className="warn">iPhone/iPad: tap Share → “Add to Home Screen”, open the app from the icon, then enable notifications.</p>}
        <div className="actions">
          <button className="primary" disabled={busy === "push"} onClick={wrap("push", async () => (await enablePush(api), "Notifications enabled on this device."))}>ENABLE ON THIS DEVICE</button>
          <button className="ghost" onClick={wrap("test", async () => `Delivered to ${(await api.testPush()).delivered} device(s).`)}>SEND TEST</button>
        </div>
      </article>

      <article className="card">
        <div className="card-top"><span>▸ COLLEGE INTEL</span></div>
        <textarea rows={4} placeholder="Paste a WhatsApp message / notice / assignment list…" value={text} onChange={(e) => setText(e.target.value)} />
        <button className="primary" disabled={!text || busy === "paste"} onClick={wrap("paste", async () => { const r = await api.paste(text); setText(""); return `${r.created.length} task(s) added (${r.provider}).`; })}>EXTRACT TASKS</button>
        <input placeholder="Calendar link (.ics / webcal://)" value={url} onChange={(e) => setUrl(e.target.value)} />
        <div className="actions">
          <button className="ghost" disabled={!url} onClick={wrap("url", async () => `${(await api.icsUrl(url)).created.length} task(s) imported.`)}>IMPORT LINK</button>
          <label className="ghost file">UPLOAD .ICS<input type="file" accept=".ics,text/calendar" hidden onChange={(e) => e.target.files[0] && wrap("ics", async () => `${(await api.icsFile(e.target.files[0])).created.length} task(s) imported.`)()} /></label>
        </div>
      </article>

      <article className="card">
        <div className="card-top"><span>▸ DO-NOT-DISTURB</span></div>
        <label>Timezone<input value={p.timezone} onChange={(e) => setP({ ...p, timezone: e.target.value })} /></label>
        <label>Busy blocks (HH:MM-HH:MM, comma separated)<textarea rows={2} value={p.busyText} onChange={(e) => setP({ ...p, busyText: e.target.value })} /></label>
        <label>Max minutes per day<input type="number" value={p.max_minutes_per_day} onChange={(e) => setP({ ...p, max_minutes_per_day: e.target.value })} /></label>
        <button className="primary" onClick={savePrefs}>SAVE</button>
      </article>

      {msg && <p className="muted">{msg}</p>}
      <button className="ghost danger" onClick={onLogout}>LOG OUT</button>
    </section>
  );
}
