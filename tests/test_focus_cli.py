import os, unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestFocusCli(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        os.environ["PM_HOME"] = str(self.store)

    def tearDown(self):
        os.environ.pop("PM_HOME", None)
        cleanup(self.store)

    def test_focus_runs(self):
        pmlib.main(["add", "x", "--priority", "high"])
        self.assertEqual(pmlib.main(["focus"]), 0)

    def test_block_then_unblock(self):
        pmlib.main(["add", "blocker"])                 # PM-1
        pmlib.main(["add", "dep"])                     # PM-2
        self.assertEqual(pmlib.main(["block", "PM-2", "--by", "PM-1"]), 0)
        self.assertEqual(pmlib.load_item(self.store / "todos" / "PM-2.md")["blocked_by"], ["PM-1"])
        self.assertEqual(pmlib.main(["unblock", "PM-2"]), 0)
        self.assertEqual(pmlib.load_item(self.store / "todos" / "PM-2.md")["blocked_by"], [])

    def test_add_needs(self):
        pmlib.main(["add", "blocker"])                 # PM-1
        pmlib.main(["add", "dep", "--needs", "PM-1"])  # PM-2
        self.assertEqual(pmlib.load_item(self.store / "todos" / "PM-2.md")["blocked_by"], ["PM-1"])

    def test_list_blocked_flag(self):
        pmlib.main(["add", "blocker"])
        pmlib.main(["add", "dep", "--needs", "PM-1"])
        self.assertEqual(pmlib.main(["list", "--blocked"]), 0)
