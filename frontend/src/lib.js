export function urlBase64ToUint8Array(b64) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from([...raw].map((c) => c.charCodeAt(0)));
}

export const PRIORITY = { 1: "ALPHA", 2: "BRAVO", 3: "CHARLIE" };

export function classify(goalName, source) {
  if (source === "college") return "CLASSIFIED: COLLEGE";
  return goalName ? `CLASSIFIED: ${goalName.toUpperCase()}` : source === "manual" ? "PERSONAL OP" : "UNASSIGNED";
}

export function todayISO(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function isOverdue(task, today = todayISO()) {
  return task.status === "pending" && !!task.due_date && task.due_date < today;
}

export function isIOS() {
  return /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}
export const isStandalone = () => window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;

export async function enablePush(api) {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) throw new Error("Push not supported here. On iPhone/iPad: Share → Add to Home Screen first.");
  const { key } = await api.pushKey();
  if (!key) throw new Error("Server has no VAPID key configured.");
  const perm = await Notification.requestPermission();
  if (perm !== "granted") throw new Error("Notification permission denied.");
  const reg = await navigator.serviceWorker.ready;
  const sub = (await reg.pushManager.getSubscription()) || (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(key) }));
  const j = sub.toJSON();
  await api.subscribe({ endpoint: j.endpoint, keys: j.keys, device: navigator.platform });
}
