import unittest
from datetime import date
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestDigest(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        self.today = date(2026, 6, 24)

    def tearDown(self):
        cleanup(self.store)

    def test_overdue_due_soon_events(self):
        pmlib.add_item(self.store, "late", type="todo", due="2026-06-20")
        pmlib.add_item(self.store, "soon", type="todo", due="2026-06-26")
        pmlib.add_item(self.store, "far", type="todo", due="2026-08-01")
        pmlib.add_item(self.store, "demo", type="event", due="2026-06-30")
        d = pmlib.digest(self.store, today=self.today)
        self.assertEqual([i["id"] for i in d["overdue"]], ["PM-1"])
        self.assertEqual([i["id"] for i in d["due_soon"]], ["PM-2"])
        self.assertEqual([i["id"] for i in d["upcoming_events"]], ["PM-4"])

    def test_closed_todo_not_overdue(self):
        pmlib.add_item(self.store, "late but done", type="todo", due="2026-06-20")
        pmlib.set_status(self.store, "PM-1", "done")
        d = pmlib.digest(self.store, today=self.today)
        self.assertEqual(d["overdue"], [])
        self.assertEqual(d["counts"].get("done"), 1)
