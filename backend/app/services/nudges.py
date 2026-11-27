"""Pure scheduling logic: pick nudge minutes inside free windows (no fixed clock time per task)."""
import random

WINDOWS = {
    "morning": (6 * 60, 12 * 60),
    "afternoon": (12 * 60, 17 * 60),
    "evening": (17 * 60, 22 * 60),
    "night": (20 * 60, 22 * 60 + 30),
    "any": (0, 24 * 60),
}


def to_min(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def fmt(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def free_windows(busy, day_start="06:00", day_end="22:30", min_len=20):
    """busy: [["HH:MM","HH:MM"], ...] -> list of (start_min, end_min) free gaps."""
    start, end = to_min(day_start), to_min(day_end)
    blocks = sorted((to_min(a), to_min(b)) for a, b in busy)
    free, cur = [], start
    for a, b in blocks:
        if a > cur:
            free.append((cur, min(a, end)))
        cur = max(cur, b)
        if cur >= end:
            break
    if cur < end:
        free.append((cur, end))
    return [(a, b) for a, b in free if b - a >= min_len]


def _slots(free, window, now_min):
    w0, w1 = WINDOWS.get(window, WINDOWS["any"])
    out = []
    for a, b in free:
        lo, hi = max(a, w0, now_min), min(b - 10, w1)
        out.extend(range(lo, hi, 5))
    return out


def pick_nudges(tasks, free, now_min=0, min_gap=45, rng=None, taken=()):
    """tasks: [{"id","priority","time_window"}] -> [(task_id, minute)] sorted by minute.

    Top-priority tasks are placed first. If gaps can't be honoured, relax to 20 min,
    then skip (never crash). Randomised so it never feels like a fixed alarm.
    """
    rng = rng or random.Random()
    picked: list[tuple[int, int]] = []
    taken = list(taken)
    for t in sorted(tasks, key=lambda x: (x.get("priority", 2), x["id"])):
        slots = _slots(free, t.get("time_window", "any"), now_min + 5)
        if not slots:
            slots = _slots(free, "any", now_min + 5)
        for gap in (min_gap, 20):
            ok = [m for m in slots if all(abs(m - p) >= gap for p in taken + [x for _, x in picked])]
            if ok:
                picked.append((t["id"], rng.choice(ok)))
                break
    return sorted(picked, key=lambda x: x[1])
