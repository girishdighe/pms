import unittest
from datetime import date
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestFocusScore(unittest.TestCase):
    today = date(2026, 6, 24)

    def _item(self, **kw):
        base = {"id": "PM-1", "status": "todo", "priority": "medium"}
        base.update(kw)
        return base

    def test_priority_tiers(self):
        self.assertEqual(pmlib.focus_score(self._item(priority="urgent"), self.today), 40)
        self.assertEqual(pmlib.focus_score(self._item(priority="low"), self.today), 10)

    def test_overdue_bonus(self):
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", due="2026-06-20"), self.today), 30)

    def test_due_windows(self):
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", due="2026-06-26"), self.today), 20)  # <=3d
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", due="2026-06-30"), self.today), 15)  # <=7d
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", due="2026-08-01"), self.today), 10)  # far

    def test_flow_bonus(self):
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", status="in_progress"), self.today), 18)
        self.assertEqual(
            pmlib.focus_score(self._item(priority="low", status="in_review"), self.today), 14)


class TestFocus(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()

    def tearDown(self):
        cleanup(self.store)

    def test_ranks_and_excludes(self):
        pmlib.add_item(self.store, "urgent", type="todo", priority="urgent")   # PM-1
        pmlib.add_item(self.store, "low", type="todo", priority="low")         # PM-2
        pmlib.add_item(self.store, "high", type="todo", priority="high")       # PM-3
        pmlib.add_item(self.store, "backlog one", type="todo")                 # PM-4
        pmlib.set_status(self.store, "PM-4", "backlog")
        pmlib.add_item(self.store, "blocker", type="todo")                     # PM-5
        pmlib.add_item(self.store, "blocked", type="todo", priority="urgent", needs=["PM-5"])  # PM-6
        f = pmlib.focus(self.store, n=3)
        # PM-5 is a normal todo (it blocks PM-6) so it stays actionable;
        # PM-2 (low) is eligible but falls below the top-3 cut.
        self.assertEqual([i["id"] for i in f["items"]], ["PM-1", "PM-3", "PM-5"])
        self.assertEqual(f["backlog"], 1)
        self.assertEqual([i["id"] for i in f["blocked"]], ["PM-6"])
        self.assertEqual(f["eligible"], 4)

    def test_assignee_filter(self):
        pmlib.add_item(self.store, "mine", type="todo", assignee="grd")
        pmlib.add_item(self.store, "theirs", type="todo", assignee="varun")
        f = pmlib.focus(self.store, assignee="grd")
        self.assertEqual([i["id"] for i in f["items"]], ["PM-1"])
