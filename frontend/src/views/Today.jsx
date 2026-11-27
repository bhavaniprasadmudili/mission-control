import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { todayISO } from "../lib";
import AddTask from "../components/AddTask";
import Briefing from "../components/Briefing";
import MissionCard from "../components/MissionCard";

export default function Today({ goals }) {
  const [tasks, setTasks] = useState(null);
  const [stats, setStats] = useState(null);
  const [adding, setAdding] = useState(false);
  const [briefing, setBriefing] = useState(false);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [t, s] = await Promise.all([api.tasks("today"), api.stats()]);
      setTasks(t);
      setStats(s);
      const pending = t.filter((x) => x.status === "pending").length;
      if (pending && localStorage.getItem("mc_briefed") !== todayISO()) setBriefing(true);
    } catch (e) {
      setMsg(e.message);
    }
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(() => document.visibilityState === "visible" && api.tasks("today").then(setTasks).catch(() => {}), 60000);
    return () => clearInterval(id);
  }, [load]);

  const plan = async (force) => {
    setBusy(true);
    setMsg("");
    try {
      const r = await api.plan(force);
      setMsg(r.provider === "template" ? "AI offline or budget used — template missions deployed." : `Planned by ${r.provider}. AI calls left today: ${r.budget_left}`);
      await load();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!tasks) return <p className="muted center">DECRYPTING…</p>;
  const pending = tasks.filter((t) => t.status === "pending");
  const pct = tasks.length ? Math.round((tasks.filter((t) => t.status === "done").length / tasks.length) * 100) : 0;

  return (
    <section>
      {briefing && <Briefing count={pending.length} onAccept={() => (localStorage.setItem("mc_briefed", todayISO()), setBriefing(false))} />}
      <header className="hud">
        <div><small>STATUS</small><b>{pct}%</b></div>
        <div><small>STREAK</small><b>{stats?.streak ?? 0}d</b></div>
        <div><small>7-DAY MIN</small><b>{stats?.minutes_done_7d ?? 0}</b></div>
        <div className="bar"><span style={{ width: `${pct}%` }} /></div>
      </header>
      <div className="toolbar">
        <button className="primary" disabled={busy} onClick={() => plan(false)}>{busy ? "PLANNING…" : "▸ GENERATE TODAY'S MISSIONS"}</button>
        <button className="ghost" onClick={() => setAdding(true)}>＋ ADD</button>
      </div>
      {msg && <p className="muted">{msg}</p>}
      {tasks.length === 0 && <p className="muted center">No active missions. Generate some, or add your own.</p>}
      <div className="grid">{tasks.map((t) => <MissionCard key={t.id} task={t} onChange={load} onError={setMsg} />)}</div>
      {adding && <AddTask goals={goals} onClose={() => setAdding(false)} onDone={() => (setAdding(false), load())} />}
    </section>
  );
}
