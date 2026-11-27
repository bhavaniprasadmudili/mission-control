from datetime import date, timedelta


def streak(done_dates: set[date], today: date) -> int:
    """Consecutive days with >=1 completion, ending today (or yesterday if today has none yet)."""
    day = today if today in done_dates else today - timedelta(days=1)
    n = 0
    while day in done_dates:
        n += 1
        day -= timedelta(days=1)
    return n
