import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import MissionCard from "../components/MissionCard";

export default function Tasks() {
  const [scope, setScope] = useState("upcoming");
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const load = useCallback(() => api.tasks(scope).then(setRows).catch((e) => setErr(e.message)), [scope]);
  useEffect(() => { load(); }, [load]);
  return (
    <section>
      <div className="tabs">
        {["upcoming", "history"].map((s) => <button key={s} className={scope === s ? "on" : ""} onClick={() => setScope(s)}>{s.toUpperCase()}</button>)}
      </div>
      {err && <p className="err">{err}</p>}
      {rows.length === 0 && <p className="muted center">Nothing here.</p>}
      <div className="grid">{rows.map((t) => <MissionCard key={t.id} task={t} onChange={load} onError={setErr} />)}</div>
    </section>
  );
}
