import os, unittest
from pathlib import Path
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestStoreResolution(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        self.prev = os.environ.pop("PM_HOME", None)

    def tearDown(self):
        cleanup(self.store)
        if self.prev is not None:
            os.environ["PM_HOME"] = self.prev

    def test_pm_home_env_wins(self):
        os.environ["PM_HOME"] = str(self.store)
        self.assertEqual(pmlib.find_store(), self.store.resolve())

    def test_walks_up_to_pmroot(self):
        os.environ.pop("PM_HOME", None)
        nested = self.store / "a" / "b"
        nested.mkdir(parents=True)
        self.assertEqual(pmlib.find_store(start=nested), self.store.resolve())
