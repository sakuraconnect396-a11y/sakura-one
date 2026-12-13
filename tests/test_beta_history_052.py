import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.beta_history_052 import SOURCE, rehearse


class HistoryTest(unittest.TestCase):
    links = [(("club", a), ("live", a.upper())) for a in ("a", "b")]
    rows = [
        ("training_logs", dict(team_id="club", athlete_id="a", id="run", detail="架空日誌")),
        ("reflection_records_052", dict(team_id="club", athlete_id="b", id="memo",
                                        status="memo", answers={"a": "架空メモ"})),
        *[("event_attendance", dict(team_id="club", athlete_id=a, event_id="day",
                                   status="absent")) for a in ("a", "b")],
    ]

    def test_everyone_without_applications(self):
        history, held = rehearse(SOURCE, self.rows, self.links, {})
        self.assertEqual((len(history), held), (4, {}))
        self.assertEqual(rehearse(SOURCE, self.rows, self.links, history), (history, {}))
        self.assertEqual(rehearse(SOURCE, [], [], history), (history, {}))
        for kind, row in self.rows:
            key = (SOURCE, "club", row["athlete_id"], kind, row.get("id", "day"))
            self.assertEqual(history[key]["source_record"], row)
            self.assertIsNot(history[key]["source_record"], row)
            self.assertEqual(history[key]["owner"], ("live", row["athlete_id"].upper()))

    def test_unmatched_and_collisions(self):
        for links in ([], [(("other", "a"), ("live", "A"))],
                      [(src, ("live", "A")) for src, dst in self.links],
                      self.links * 2):
            history, held = rehearse(SOURCE, self.rows, links, {})
            self.assertEqual((history, len(held)), ({}, 4))

    def test_no_overwrite_or_cross_project(self):
        history, _ = rehearse(SOURCE, self.rows, self.links, {})
        kind, row = self.rows[0]
        for record, links in [(dict(row, detail="更新"), self.links),
                              (row, [(("club", "a"), ("live", "B"))])]:
            result, held = rehearse(SOURCE, [(kind, record)], links, history)
            self.assertEqual((result, len(held)), (history, 1))
        for student, owner in [("a", "C"), ("c", "A")]:
            new = dict(row, id="another", athlete_id=student)
            links = [(("club", student), ("live", owner))]
            result, held = rehearse(SOURCE, [(kind, new)], links, history)
            self.assertEqual((result, len(held)), (history, 1))
        with self.assertRaises(ValueError):
            rehearse("other", self.rows, self.links, {})
        with self.assertRaises(ValueError):
            rehearse(SOURCE, self.rows * 2, self.links, {})


if __name__ == "__main__":
    unittest.main()
