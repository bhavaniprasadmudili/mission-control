import { useCallback, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api";
import Login from "./views/Login";
import Today from "./views/Today";
import Tasks from "./views/Tasks";
import Goals from "./views/Goals";
import Settings from "./views/Settings";

const TABS = [["today", "MISSIONS", "◉"], ["tasks", "QUEUE", "≡"], ["goals", "GOALS", "◎"], ["settings", "SYSTEM", "⚙"]];

export default function App() {
  const [authed, setAuthed] = useState(!!getToken());
  const [tab, setTab] = useState("today");
  const [me, setMe] = useState(null);
  const [goals, setGoals] = useState([]);

  const logout = useCallback(() => { setToken(null); setAuthed(false); setMe(null); }, []);
  const reloadMe = useCallback(() => api.me().then(setMe), []);
  const reloadGoals = useCallback(() => api.goals().then(setGoals), []);

  useEffect(() => {
    window.addEventListener("mc-logout", logout);
    return () => window.removeEventListener("mc-logout", logout);
  }, [logout]);

  useEffect(() => {
    if (authed) Promise.all([reloadMe(), reloadGoals()]).catch(() => {});
  }, [authed, reloadMe, reloadGoals]);

  if (!authed) return <Login onDone={() => setAuthed(true)} />;
  if (!me) return <p className="muted center">ESTABLISHING LINK…</p>;

  return (
    <div className="shell">
      <nav className="nav" aria-label="Primary">
        <div className="logo">◎ MISSION<br />CONTROL</div>
        {TABS.map(([id, label, icon]) => (
          <button key={id} className={tab === id ? "on" : ""} onClick={() => setTab(id)}><span>{icon}</span><em>{label}</em></button>
        ))}
      </nav>
      <main className="main">
        {tab === "today" && <Today goals={goals} />}
        {tab === "tasks" && <Tasks />}
        {tab === "goals" && <Goals goals={goals} reload={reloadGoals} />}
        {tab === "settings" && <Settings prefs={me.prefs} reloadMe={reloadMe} onLogout={logout} />}
      </main>
    </div>
  );
}
