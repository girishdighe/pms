import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestIds(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()

    def tearDown(self):
        cleanup(self.store)

    def test_sequential_no_collision(self):
        ids = [pmlib.next_id(self.store) for _ in range(3)]
        self.assertEqual(ids, ["PM-1", "PM-2", "PM-3"])

    def test_counter_persisted(self):
        pmlib.next_id(self.store)
        self.assertEqual(pmlib.read_counter(self.store), 1)
