import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestStatus(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        self.p = pmlib.add_item(self.store, "task one", type="todo")

    def tearDown(self):
        cleanup(self.store)

    def test_find_item_path(self):
        self.assertEqual(pmlib.find_item_path(self.store, "PM-1"), self.p)
        self.assertIsNone(pmlib.find_item_path(self.store, "PM-999"))

    def test_set_status_updates_and_stamps(self):
        pmlib.set_status(self.store, "PM-1", "in_review")
        item = pmlib.load_item(self.p)
        self.assertEqual(item["status"], "in_review")
        self.assertIn("updated", item)

    def test_set_status_rejects_unknown(self):
        with self.assertRaises(ValueError):
            pmlib.set_status(self.store, "PM-1", "bogus")
