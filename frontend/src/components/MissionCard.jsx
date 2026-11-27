import { api } from "../api";
import { PRIORITY, classify, isOverdue } from "../lib";
import HoldButton from "./HoldButton";

export default function MissionCard({ task, onChange, onError }) {
  const done = task.status === "done";
  const run = (fn) => async () => {
    try {
      await fn(task.id);
      onChange();
    } catch (e) {
      onError(e.message);
    }
  };
  return (
    <article className={`card ${done ? "done" : ""} ${isOverdue(task) ? "overdue" : ""}`}>
      <i className="br tl" /><i className="br tr" /><i className="br bl" /><i className="br brr" />
      <div className="card-top">
        <span>{done ? "✔ MISSION ACCOMPLISHED" : isOverdue(task) ? "▲ OVERDUE — RESCHEDULE" : "▸ NEW MISSION"}</span>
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
        {done ? (
          <button className="ghost" onClick={run(api.reopen)}>REOPEN</button>
        ) : (
          <>
            <HoldButton onComplete={run(api.complete)} />
            <button className="ghost" onClick={run(api.skip)}>LATER</button>
          </>
        )}
        <button className="ghost danger" aria-label="Delete" onClick={run(api.delTask)}>✕</button>
      </div>
    </article>
  );
}
