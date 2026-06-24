import unittest, subprocess
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestSync(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        subprocess.run(["git", "init"], cwd=self.store, capture_output=True)

    def tearDown(self):
        cleanup(self.store)

    def test_sync_without_remote_reports_failure_gracefully(self):
        ok, msg = pmlib.git_sync(self.store)
        self.assertFalse(ok)
        self.assertIsInstance(msg, str)
        self.assertTrue(len(msg) > 0)
