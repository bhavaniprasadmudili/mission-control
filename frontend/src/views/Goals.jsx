import { useState } from "react";
import { api } from "../api";

export default function Goals({ goals, reload }) {
  const [f, setF] = useState({ name: "", why: "", weekly_target_minutes: 300 });
  const [err, setErr] = useState("");
  const add = async (e) => {
    e.preventDefault();
    try {
      await api.addGoal({ ...f, weekly_target_minutes: Number(f.weekly_target_minutes) });
      setF({ name: "", why: "", weekly_target_minutes: 300 });
      reload();
    } catch (ex) { setErr(ex.message); }
  };
  return (
    <section>
      <p className="muted">Goals feed the Planner agent. The “why” makes the missions personal.</p>
      <form className="card sheet-inline" onSubmit={add}>
        <input placeholder="Goal (GATE, Coding, Business…)" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} required />
        <input placeholder="Why does this matter to you?" value={f.why} onChange={(e) => setF({ ...f, why: e.target.value })} />
        <input type="number" min="0" value={f.weekly_target_minutes} onChange={(e) => setF({ ...f, weekly_target_minutes: e.target.value })} />
        {err && <p className="err">{err}</p>}
        <button className="primary">ADD GOAL</button>
      </form>
      <div className="grid">
        {goals.map((g) => (
          <article className="card" key={g.id}>
            <div className="card-top"><span>▸ OBJECTIVE</span><span>{g.weekly_target_minutes} MIN/WK</span></div>
            <h3>{g.name}</h3>
            {g.why && <p className="notes">{g.why}</p>}
            <div className="actions"><button className="ghost danger" onClick={async () => { await api.delGoal(g.id); reload(); }}>REMOVE</button></div>
          </article>
        ))}
      </div>
    </section>
  );
}
