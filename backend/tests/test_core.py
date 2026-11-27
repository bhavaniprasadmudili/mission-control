"""Stdlib-only tests for the pure logic. Run: python -m unittest discover -s tests -p 'test_core.py'  (or pytest)."""
import json
import random
import unittest
from datetime import date

from app.services import ics, llm, nudges, planner, stats

BUSY = [["00:00", "07:45"], ["07:45", "10:15"], ["10:15", "16:30"], ["22:30", "23:59"]]


class NudgeTests(unittest.TestCase):
    def test_free_windows(self):
        self.assertEqual(nudges.free_windows(BUSY), [(16 * 60 + 30, 22 * 60 + 30)])

    def test_free_windows_drops_short_gaps(self):
        self.assertEqual(nudges.free_windows([["06:00", "12:00"], ["12:10", "22:30"]]), [])

    def test_pick_respects_gap_and_free(self):
        free = nudges.free_windows(BUSY)
        tasks = [{"id": i, "priority": 1 + i % 3, "time_window": "any"} for i in range(5)]
        for seed in range(50):
            res = nudges.pick_nudges(tasks, free, rng=random.Random(seed))
            self.assertEqual(len(res), 5)
            mins = [m for _, m in res]
            self.assertTrue(all(16 * 60 + 30 <= m < 22 * 60 + 30 for m in mins))
            self.assertTrue(all(b - a >= 20 for a, b in zip(mins, mins[1:])))

    def test_window_preference_and_now(self):
        free = nudges.free_windows(BUSY)
        res = nudges.pick_nudges([{"id": 1, "priority": 1, "time_window": "night"}], free, rng=random.Random(1))
        self.assertGreaterEqual(res[0][1], 20 * 60)
        res = nudges.pick_nudges([{"id": 1, "priority": 1, "time_window": "any"}], free, now_min=21 * 60, rng=random.Random(1))
        self.assertGreaterEqual(res[0][1], 21 * 60)

    def test_no_slots_does_not_crash(self):
        self.assertEqual(nudges.pick_nudges([{"id": 1, "priority": 1}], [], rng=random.Random(1)), [])


class IcsTests(unittest.TestCase):
    SAMPLE = (
        "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nSUMMARY:DBMS Assignment\\, Unit 3\r\n"
        "DTSTART;VALUE=DATE:20261130\r\nDESCRIPTION:Submit on\r\n  portal\r\nEND:VEVENT\r\n"
        "BEGIN:VTODO\r\nSUMMARY:Lab record\r\nDUE:20261205T093000Z\r\nEND:VTODO\r\n"
        "BEGIN:VEVENT\r\nDTSTART:20261201\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )

    def test_parse(self):
        items = ics.parse_ics(self.SAMPLE)
        self.assertEqual(len(items), 2)  # event without SUMMARY skipped
        self.assertEqual(items[0]["title"], "DBMS Assignment, Unit 3")
        self.assertEqual(items[0]["due_date"], date(2026, 11, 30))
        self.assertIn("Submit on", items[0]["notes"])
        self.assertEqual(items[1]["due_date"], date(2026, 12, 5))

    def test_garbage(self):
        self.assertEqual(ics.parse_ics("hello"), [])


class StreakTests(unittest.TestCase):
    def test_streak(self):
        t = date(2026, 11, 26)
        d = lambda n: date(2026, 11, n)
        self.assertEqual(stats.streak({d(26), d(25), d(24)}, t), 3)
        self.assertEqual(stats.streak({d(25), d(24)}, t), 2)  # today not done yet, streak alive
        self.assertEqual(stats.streak({d(23)}, t), 0)
        self.assertEqual(stats.streak(set(), t), 0)


class FakeProvider(llm.Provider):
    def __init__(self, name, outputs):
        self.name, self.outputs, self.calls = name, list(outputs), 0

    def generate(self, prompt, system=""):
        self.calls += 1
        out = self.outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return out


GOOD = json.dumps({"tasks": [
    {"title": "Solve 3 DSA problems", "goal": "gate", "minutes": 60, "priority": 1, "time_window": "evening"},
    {"title": "English speaking", "goal": "Unknown", "minutes": 400, "priority": 9, "time_window": "weird"},
    {"title": "", "minutes": 10},
]})


class LLMTests(unittest.TestCase):
    def v(self, data):
        return planner.validate_plan(data, ["GATE"], 240)

    def test_extract_json_fenced(self):
        self.assertEqual(llm.extract_json('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(llm.extract_json('Sure! {"a": 2} hope that helps'), {"a": 2})
        with self.assertRaises(llm.LLMError):
            llm.extract_json("no json")

    def test_fallback_chain(self):
        flaky = FakeProvider("flaky", [llm.LLMError("HTTP 429")])
        ok = FakeProvider("ok", ["```json\n" + GOOD + "\n```"])
        name, tasks = llm.Router([flaky, ok]).generate_json("x", self.v)
        self.assertEqual(name, "ok")
        self.assertEqual(flaky.calls, 1)  # HTTP error: no retry on same provider
        self.assertEqual(tasks[0]["goal"], "GATE")
        self.assertEqual(tasks[1]["minutes"], 180)  # clamped
        self.assertEqual(tasks[1]["priority"], 3)
        self.assertEqual(tasks[1]["time_window"], "any")
        self.assertEqual(len(tasks), 2)  # blank title dropped

    def test_invalid_output_retries_once_then_next(self):
        bad = FakeProvider("bad", ["nope", '{"tasks": []}'])
        ok = FakeProvider("ok", [GOOD])
        name, _ = llm.Router([bad, ok]).generate_json("x", self.v)
        self.assertEqual((name, bad.calls), ("ok", 2))

    def test_all_fail(self):
        with self.assertRaises(llm.LLMError):
            llm.Router([FakeProvider("a", [llm.LLMError("HTTP 500")])]).generate_json("x", self.v)
        with self.assertRaises(llm.LLMError):
            llm.Router([]).generate_json("x", self.v)

    def test_total_minutes_capped(self):
        data = {"tasks": [{"title": f"t{i}", "minutes": 100} for i in range(5)]}
        self.assertEqual(sum(t["minutes"] for t in planner.validate_plan(data, [], 240)), 200)


class PlannerTests(unittest.TestCase):
    def test_fallback_plan(self):
        goals = [{"name": g} for g in ["GATE", "Coding", "English"]]
        p = planner.fallback_plan(goals, 60)
        self.assertEqual(len(p), 2)
        self.assertEqual(planner.fallback_plan([], 240), [])

    def test_heuristic_parse(self):
        txt = "- Submit DBMS record 2026-12-01\n2) OS quiz on 5/12\n\nok\n"
        r = planner.heuristic_parse(txt, today=date(2026, 11, 26))
        self.assertEqual([x["due_date"] for x in r], [date(2026, 12, 1), date(2026, 12, 5)])
        self.assertTrue(r[0]["title"].startswith("Submit DBMS"))

    def test_validate_parsed(self):
        r = planner.validate_parsed({"tasks": [{"title": "A", "due_date": "2026-12-01", "minutes": 20}, {"title": "B", "due_date": "bad"}]})
        self.assertEqual(r[0]["due_date"], date(2026, 12, 1))
        self.assertIsNone(r[1]["due_date"])
        with self.assertRaises(ValueError):
            planner.validate_parsed({"tasks": []})


if __name__ == "__main__":
    unittest.main()
