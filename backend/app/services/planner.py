"""Planner + Parser agents: prompts, strict validation, and a no-AI fallback."""
import re
from datetime import date

WINDOWS = {"morning", "afternoon", "evening", "night", "any"}

SYSTEM = (
    "You are MISSION CONTROL, a calm, precise planning agent for ONE person. "
    "Reply with JSON only, no prose. Never assign clock times, only a time_window."
)


def plan_prompt(goals: list[dict], carry: list[dict], recent: dict, max_minutes: int) -> str:
    gl = "\n".join(f"- {g['name']}: {g.get('why') or 'no reason given'} (weekly target {g.get('weekly_target_minutes', 300)} min)" for g in goals) or "- (no goals yet)"
    cl = "\n".join(f"- {c['title']}" for c in carry) or "- none"
    return (
        f"Goals:\n{gl}\n\nCarried over from earlier days (make them smaller, no guilt):\n{cl}\n\n"
        f"Last 7 days: {recent.get('done', 0)} done, {recent.get('missed', 0)} missed.\n"
        f"Create today's missions: 3 to 6 tasks, total <= {max_minutes} minutes, each tied to one goal.\n"
        'JSON schema: {"tasks":[{"title":str,"goal":str,"minutes":int,"priority":1-3,'
        '"time_window":"morning|afternoon|evening|night|any"}]}'
    )


def validate_plan(data, goal_names: list[str], max_minutes: int) -> list[dict]:
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list) or not data["tasks"]:
        raise ValueError("tasks missing")
    names = {n.lower(): n for n in goal_names}
    out, total = [], 0
    for t in data["tasks"][:6]:
        if not isinstance(t, dict) or not str(t.get("title", "")).strip():
            continue
        minutes = int(t.get("minutes") or 30)
        minutes = max(5, min(180, minutes))
        if total + minutes > max_minutes:
            continue
        total += minutes
        win = str(t.get("time_window", "any")).lower()
        out.append(
            {
                "title": str(t["title"]).strip()[:300],
                "goal": names.get(str(t.get("goal", "")).lower()),
                "minutes": minutes,
                "priority": min(3, max(1, int(t.get("priority") or 2))),
                "time_window": win if win in WINDOWS else "any",
            }
        )
    if not out:
        raise ValueError("no valid tasks")
    return out


def fallback_plan(goals: list[dict], max_minutes: int) -> list[dict]:
    """Used when AI budget is spent or every provider fails: app must still work."""
    wins = ["morning", "afternoon", "evening", "night"]
    out, total = [], 0
    for i, g in enumerate(goals[:5]):
        m = 30
        if total + m > max_minutes:
            break
        total += m
        out.append({"title": f"30 min focused session: {g['name']}", "goal": g["name"], "minutes": m,
                    "priority": 2 if i else 1, "time_window": wins[i % len(wins)]})
    return out


def parse_prompt(text: str) -> str:
    return (
        "Extract actionable tasks from this college message/notes. Today is "
        f"{date.today().isoformat()}.\nText:\n\"\"\"\n{text[:4000]}\n\"\"\"\n"
        'JSON: {"tasks":[{"title":str,"due_date":"YYYY-MM-DD or null","minutes":int}]}'
    )


def validate_parsed(data) -> list[dict]:
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise ValueError("tasks missing")
    out = []
    for t in data["tasks"][:30]:
        title = str(t.get("title", "")).strip()
        if not title:
            continue
        due = None
        if t.get("due_date"):
            try:
                due = date.fromisoformat(str(t["due_date"])[:10])
            except ValueError:
                due = None
        out.append({"title": title[:300], "due_date": due, "est_minutes": t.get("minutes") if isinstance(t.get("minutes"), int) else None})
    if not out:
        raise ValueError("no tasks parsed")
    return out


_DATE = re.compile(r"(\d{4})-(\d{2})-(\d{2})|(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?")


def heuristic_parse(text: str, today: date | None = None) -> list[dict]:
    """No-AI fallback: one task per non-empty line; understands YYYY-MM-DD and dd/mm[/yyyy]."""
    today = today or date.today()
    out = []
    for line in text.splitlines():
        line = re.sub(r"^[\s\-\*\u2022\d.)]+(?=\D)", "", line).strip() if not _DATE.match(line.strip()) else line.strip()
        if len(line) < 3:
            continue
        due = None
        m = _DATE.search(line)
        if m:
            try:
                if m.group(1):
                    due = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                else:
                    y = int(m.group(6)) if m.group(6) else today.year
                    y += 2000 if y < 100 else 0
                    due = date(y, int(m.group(5)), int(m.group(4)))
            except ValueError:
                due = None
        out.append({"title": line[:300], "due_date": due, "est_minutes": None})
    return out
