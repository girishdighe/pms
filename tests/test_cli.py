import os, unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestCli(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        os.environ["PM_HOME"] = str(self.store)

    def tearDown(self):
        os.environ.pop("PM_HOME", None)
        cleanup(self.store)

    def test_add_creates_file(self):
        rc = pmlib.main(["add", "first task", "--priority", "high"])
        self.assertEqual(rc, 0)
        self.assertTrue((self.store / "todos" / "PM-1.md").exists())

    def test_done_changes_status(self):
        pmlib.main(["add", "x"])
        pmlib.main(["done", "PM-1"])
        item = pmlib.load_item(self.store / "todos" / "PM-1.md")
        self.assertEqual(item["status"], "done")

    def test_digest_runs(self):
        self.assertEqual(pmlib.main(["digest"]), 0)
