import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        pmlib.add_item(self.store, "blocker", type="todo")                    # PM-1
        pmlib.add_item(self.store, "dep", type="todo", needs=["PM-1"])        # PM-2

    def tearDown(self):
        cleanup(self.store)

    def test_list_blocked_filter(self):
        blocked = pmlib.list_items(self.store, type="todo", blocked=True)
        self.assertEqual([i["id"] for i in blocked], ["PM-2"])
        unblocked = pmlib.list_items(self.store, type="todo", blocked=False)
        self.assertEqual([i["id"] for i in unblocked], ["PM-1"])

    def test_board_marks_blocked(self):
        out = pmlib.render_board(self.store)
        self.assertIn("⛔", out)
        self.assertIn("PM-2", out)

    def test_digest_has_focus_ids(self):
        d = pmlib.digest(self.store)
        self.assertIn("focus", d)
        self.assertIn("PM-1", d["focus"])      # PM-1 actionable, PM-2 blocked
        self.assertNotIn("PM-2", d["focus"])
