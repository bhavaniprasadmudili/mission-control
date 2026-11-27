const BASE = import.meta.env.VITE_API_URL || "";
const KEY = "mc_token";

export const getToken = () => localStorage.getItem(KEY);
export const setToken = (t) => (t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY));

async function req(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body) headers["Content-Type"] = "application/json";
  const res = await fetch(BASE + path, { method, headers, body: form || (body ? JSON.stringify(body) : undefined) });
  if (res.status === 401 && path !== "/api/auth/login") {
    setToken(null);
    window.dispatchEvent(new Event("mc-logout"));
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch (_) {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  login: (email, password) => req("/api/auth/login", { method: "POST", body: { email, password } }),
  me: () => req("/api/auth/me"),
  savePrefs: (p) => req("/api/prefs", { method: "PUT", body: p }),
  tasks: (scope) => req(`/api/tasks?scope=${scope}`),
  stats: () => req("/api/tasks/stats"),
  addTask: (t) => req("/api/tasks", { method: "POST", body: t }),
  complete: (id) => req(`/api/tasks/${id}/complete`, { method: "POST" }),
  skip: (id) => req(`/api/tasks/${id}/skip`, { method: "POST" }),
  reopen: (id) => req(`/api/tasks/${id}/reopen`, { method: "POST" }),
  delTask: (id) => req(`/api/tasks/${id}`, { method: "DELETE" }),
  goals: () => req("/api/goals"),
  addGoal: (g) => req("/api/goals", { method: "POST", body: g }),
  delGoal: (id) => req(`/api/goals/${id}`, { method: "DELETE" }),
  plan: (force = false) => req(`/api/ai/plan?force=${force}`, { method: "POST" }),
  budget: () => req("/api/ai/budget"),
  paste: (text) => req("/api/imports/paste", { method: "POST", body: { text } }),
  icsUrl: (url) => req("/api/imports/ics-url", { method: "POST", body: { url } }),
  icsFile: (file) => {
    const f = new FormData();
    f.append("file", file);
    return req("/api/imports/ics", { method: "POST", form: f });
  },
  pushKey: () => req("/api/push/key"),
  subscribe: (sub) => req("/api/push/subscribe", { method: "POST", body: sub }),
  testPush: () => req("/api/push/test", { method: "POST" }),
};
