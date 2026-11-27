import { useRef, useState } from "react";
import { api } from "../api";
import { PRIORITY, classify, isOverdue } from "../lib";
import HoldButton from "./HoldButton";

export default function MissionCard({ task, onChange, onError }) {
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const done = task.status === "done";
  const skipped = task.status === "skipped";
  const closed = done || skipped;
  const run = (fn) => async () => {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      await fn(task.id);
      await onChange();
    } catch (e) {
      onError(e.message);
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  };
  return (
    <article className={`card ${done ? "done" : ""} ${skipped ? "skipped" : ""} ${isOverdue(task) ? "overdue" : ""}`}>
      <i className="br tl" /><i className="br tr" /><i className="br bl" /><i className="br brr" />
      <div className="card-top">
        <span>{done ? "✔ MISSION ACCOMPLISHED" : skipped ? "⏭ SKIPPED" : isOverdue(task) ? "▲ OVERDUE — RESCHEDULE" : "▸ NEW MISSION"}</span>
        <span>{classify(task.goal_name, task.source)}</span>
      </div>
      <h3>{task.title}</h3>
      <div className="meta">
        <span>WINDOW: {task.time_window.toUpperCase()}</span>
        {task.est_minutes && <span>EST: {task.est_minutes} MIN</span>}
        <span>PRIORITY: {PRIORITY[task.priority]}</span>
        {task.due_date && <span>DUE: {task.due_date}</span>}
      </div>
      {task.notes && <p className="notes">{task.notes}</p>}
      <div className="actions">
        {closed ? (
          <button className="ghost" disabled={busy} onClick={run(api.reopen)}>REOPEN</button>
        ) : (
          <>
            <HoldButton disabled={busy} onComplete={run(api.complete)} />
            <button className="ghost" disabled={busy} onClick={run(api.skip)}>SKIP</button>
          </>
        )}
        <button className="ghost danger" disabled={busy} aria-label="Delete" onClick={run(api.delTask)}>✕</button>
      </div>
    </article>
  );
}