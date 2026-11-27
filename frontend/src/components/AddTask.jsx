import { useState } from "react";
import { api } from "../api";
import { todayISO } from "../lib";

export default function AddTask({ goals, onClose, onDone }) {
  const [f, setF] = useState({ title: "", source: "manual", est_minutes: "", priority: 2, time_window: "any", due_date: todayISO(), goal_id: "" });
  const [err, setErr] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.addTask({
        ...f,
        est_minutes: f.est_minutes ? Number(f.est_minutes) : null,
        priority: Number(f.priority),
        goal_id: f.goal_id ? Number(f.goal_id) : null,
        due_date: f.due_date || null,
      });
      onDone();
    } catch (ex) {
      setErr(ex.message);
    }
  };
  return (
    <div className="modal" onClick={onClose}>
      <form className="card sheet" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
        <div className="card-top"><span>▸ NEW OPERATION</span><button type="button" className="ghost" onClick={onClose}>✕</button></div>
        <input autoFocus placeholder="Mission title" value={f.title} onChange={set("title")} required maxLength={300} />
        <div className="row">
          <select value={f.source} onChange={set("source")}><option value="manual">Personal</option><option value="college">College</option></select>
          <input type="date" value={f.due_date} onChange={set("due_date")} />
        </div>
        <div className="row">
          <select value={f.time_window} onChange={set("time_window")}>{["any", "morning", "afternoon", "evening", "night"].map((w) => <option key={w}>{w}</option>)}</select>
          <select value={f.priority} onChange={set("priority")}><option value={1}>Alpha</option><option value={2}>Bravo</option><option value={3}>Charlie</option></select>
        </div>
        <div className="row">
          <input type="number" min="1" max="600" placeholder="Minutes" value={f.est_minutes} onChange={set("est_minutes")} />
          <select value={f.goal_id} onChange={set("goal_id")}><option value="">No goal</option>{goals.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select>
        </div>
        {err && <p className="err">{err}</p>}
        <button className="primary">DEPLOY</button>
      </form>
    </div>
  );
}
