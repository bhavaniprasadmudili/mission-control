import { useState } from "react";
import { api, setToken } from "../api";

export default function Login({ onDone }) {
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      const { access_token } = await api.login(email, pw);
      setToken(access_token);
      onDone();
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <main className="login">
      <form className="card" onSubmit={submit}>
        <i className="br tl" /><i className="br tr" /><i className="br bl" /><i className="br brr" />
        <div className="card-top"><span>▸ SECURE CHANNEL</span><span>AUTH REQUIRED</span></div>
        <h1>MISSION CONTROL</h1>
        <input type="email" autoComplete="username" placeholder="agent@email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input type="password" autoComplete="current-password" placeholder="passphrase" value={pw} onChange={(e) => setPw(e.target.value)} required />
        {err && <p className="err">{err}</p>}
        <button className="primary" disabled={busy}>{busy ? "VERIFYING…" : "AUTHENTICATE"}</button>
      </form>
    </main>
  );
}
