import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestBlockedModel(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()

    def tearDown(self):
        cleanup(self.store)

    def test_add_with_needs_writes_blocked_by(self):
        pmlib.add_item(self.store, "blocker", type="todo")          # PM-1
        p = pmlib.add_item(self.store, "dependent", type="todo", needs=["PM-1"])  # PM-2
        item = pmlib.load_item(p)
        self.assertEqual(item["blocked_by"], ["PM-1"])

    def test_is_blocked_true_until_blocker_closed(self):
        pmlib.add_item(self.store, "blocker", type="todo")          # PM-1
        dep = pmlib.load_item(pmlib.add_item(self.store, "dep", type="todo", needs=["PM-1"]))
        self.assertTrue(pmlib.is_blocked(self.store, dep))
        pmlib.set_status(self.store, "PM-1", "done")
        dep = pmlib.load_item(self.store / "todos" / "PM-2.md")
        self.assertFalse(pmlib.is_blocked(self.store, dep))

    def test_dangling_blocker_does_not_block(self):
        dep = pmlib.load_item(pmlib.add_item(self.store, "dep", type="todo", needs=["PM-99"]))
        self.assertFalse(pmlib.is_blocked(self.store, dep))

    def test_no_blocked_by_is_not_blocked(self):
        it = pmlib.load_item(pmlib.add_item(self.store, "free", type="todo"))
        self.assertFalse(pmlib.is_blocked(self.store, it))


class TestBlockerOps(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        pmlib.add_item(self.store, "a", type="todo")   # PM-1
        pmlib.add_item(self.store, "b", type="todo")   # PM-2
        pmlib.add_item(self.store, "c", type="todo")   # PM-3

    def tearDown(self):
        cleanup(self.store)

    def test_add_blockers_appends_unique(self):
        pmlib.add_blockers(self.store, "PM-3", ["PM-1"])
        pmlib.add_blockers(self.store, "PM-3", ["PM-1", "PM-2"])
        item = pmlib.load_item(self.store / "todos" / "PM-3.md")
        self.assertEqual(item["blocked_by"], ["PM-1", "PM-2"])

    def test_add_blockers_unknown_id_errors(self):
        with self.assertRaises(ValueError):
            pmlib.add_blockers(self.store, "PM-3", ["PM-99"])

    def test_self_block_rejected(self):
        with self.assertRaises(ValueError):
            pmlib.add_blockers(self.store, "PM-3", ["PM-3"])

    def test_remove_one_and_clear_all(self):
        pmlib.add_blockers(self.store, "PM-3", ["PM-1", "PM-2"])
        pmlib.remove_blockers(self.store, "PM-3", ["PM-1"])
        self.assertEqual(pmlib.load_item(self.store / "todos" / "PM-3.md")["blocked_by"], ["PM-2"])
        pmlib.remove_blockers(self.store, "PM-3")
        self.assertEqual(pmlib.load_item(self.store / "todos" / "PM-3.md")["blocked_by"], [])
