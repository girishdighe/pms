import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestQuery(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        pmlib.add_item(self.store, "infra task", type="todo", assignee="grd", tags=["infra"])
        pmlib.add_item(self.store, "varun task", type="todo", assignee="varun", tags=["ui"])
        pmlib.add_item(self.store, "the big call", type="decision")
        pmlib.add_item(self.store, "fluidprism demo", type="event", due="2026-06-30")

    def tearDown(self):
        cleanup(self.store)

    def test_list_filters(self):
        grd = pmlib.list_items(self.store, type="todo", assignee="grd")
        self.assertEqual([i["id"] for i in grd], ["PM-1"])
        ui = pmlib.list_items(self.store, tag="ui")
        self.assertEqual([i["id"] for i in ui], ["PM-2"])

    def test_search(self):
        hits = pmlib.search(self.store, "demo")
        self.assertEqual([i["id"] for i in hits], ["PM-4"])

    def test_log_returns_decisions_and_events(self):
        entries = pmlib.log(self.store)
        types = {e["type"] for e in entries}
        self.assertEqual(types, {"decision", "event"})
