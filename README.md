# MISSION CONTROL: personal spy-style task app

Single-user app. AI (free models) creates your daily missions, you add your own college tasks,
and you finish each mission with a **hold-to-complete** button. No fixed clock times: you get
random nudges inside your free windows, and nudges stop the moment you complete a task.

```
backend/   FastAPI + SQLAlchemy + Neon Postgres  (auth, tasks, AI agents, imports, web push)
frontend/  React + Vite PWA                     (phone, tablet, laptop; installable)
```

## 0. Security first
Credentials you pasted in chat are compromised. **Rotate all of them** (Neon password, SECRET_KEY, AI key)
and put the NEW values only in `backend/.env` (git-ignored). Never commit `.env`.

## 1. Run locally
```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # fill NEW values
python scripts/gen_vapid.py                               # paste both keys into .env
python -m app.cli create-user you@example.com             # your ONLY account (no signup exists)
uvicorn app.main:app --reload --port 8000                 # docs: http://127.0.0.1:8000/api/docs

# frontend (new terminal)
cd frontend && npm install && npm run dev                 # http://localhost:5173
```
Tip: for a quick local trial leave `DATABASE_URL` as the default SQLite (`sqlite:///./dev.db`).

## 2. Tests
```bash
cd backend
python -m unittest discover -s tests -p "test_core.py"    # 16 pure-logic tests (no installs needed)
pytest                                                    # + API tests (auth, tasks, AI fallback, imports, cron/push)
cd ../frontend && npm test                                # JS helper tests
```
Manual checklist: login, no signup route, add manual task, hold-to-complete, generate missions (AI off →
template), paste a WhatsApp message, import .ics, enable notifications, test push, install as app on each device.

## 3. How the pieces behave
| Feature | How |
|---|---|
| Daily missions | `POST /api/ai/plan`. Gemini → Groq → OpenRouter → Ollama fallback chain; invalid JSON is validated/retried; if all fail or budget (`AI_DAILY_BUDGET`) is spent, a template plan is used so the app always works |
| No fixed time | Tasks only have a window (morning/afternoon/evening/night/any). Nudges are random minutes inside your free windows (Settings → Do-not-disturb), ≥45 min apart |
| Complete | Hold 0.6 s (or Enter/Space). Completing cancels that task's remaining nudges |
| College tasks | Add manually (Personal/College), paste text (AI or heuristic parser), upload/link `.ics` (duplicates skipped) |
| Auth | One user created via CLI, bcrypt + JWT, login rate-limit, no signup endpoint |

## 4. Deploy (website + app)
**A. Database**: already Neon. Use the rotated `DATABASE_URL`.

**B. Backend → Render Free**
1. Push repo to a **private** GitHub repo (`.env` is ignored).
2. Render → New → Blueprint → pick repo (uses `render.yaml`). It specifies the Free instance, Ohio region, and `backend` root directory. Do not select a paid instance.
3. Set `DATABASE_URL` (rotated Neon URL), `SECRET_KEY`, `CRON_TOKEN`, and fresh `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` values. Set `VAPID_SUBJECT=mailto:<your-email>`, `DEFAULT_TIMEZONE=Asia/Kolkata`, `MAX_UPLOAD_MB=10`, and `CORS_ORIGINS` to the exact frontend origin (HTTPS, no trailing slash). Leave `LLM_API_KEY` and `GROQ_API_KEY` unset; template missions remain available.
4. Create your user once: Render Shell (or locally with the production `DATABASE_URL`): `python -m app.cli create-user you@example.com`.
5. Check `https://<api>/api/health`.

**C. Scheduler (needed for push)**: free tiers sleep, so use an external cron (e.g. cron-job.org):
`POST https://<api>/api/cron/tick` every 5 minutes with header `X-Cron-Token: <CRON_TOKEN>`.
This also keeps the free server awake. Free-tier limits may change; verify them before relying on continuous availability.

**D. Frontend → Vercel / Netlify / Cloudflare Pages**
Root dir `frontend`, build `npm run build`, output `dist`, env `VITE_API_URL=https://<api>`.
HTTPS is automatic (required for push and install). `vercel.json` handles SPA routing.

**E. Install as an app (no app store)**
- Android: Chrome → ⋮ → Install app. Then Settings → ENABLE NOTIFICATIONS.
- iPhone/iPad: Safari → Share → Add to Home Screen → open from icon → enable notifications (iOS 16.4+).
- Laptop: Chrome/Edge → install icon in address bar.
- Later, optional: Play Store via Bubblewrap/TWA or Capacitor wrapper (needs a Play developer account).

## 5. Next upgrades
Alembic migrations, Google Classroom OAuth, streak/weekly report screen, offline queue, backup export.
