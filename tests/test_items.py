import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestItems(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()

    def tearDown(self):
        cleanup(self.store)

    def test_load_item(self):
        p = self.store / "todos" / "PM-1.md"
        p.write_text("---\nid: PM-1\nstatus: todo\n---\nhi\n")
        item = pmlib.load_item(p)
        self.assertEqual(item["id"], "PM-1")
        self.assertEqual(item["_body"].strip(), "hi")
        self.assertEqual(item["_path"], p)

    def test_iter_skips_malformed(self):
        (self.store / "todos" / "good.md").write_text("---\nid: PM-1\nstatus: todo\n---\nx\n")
        (self.store / "todos" / "bad.md").write_text("no frontmatter here")
        items, errors = pmlib.iter_items(self.store)
        self.assertEqual([i["id"] for i in items], ["PM-1"])
        self.assertTrue(any("bad.md" in e for e in errors))

    def test_slugify(self):
        self.assertEqual(pmlib.slugify("Move PM system: Oracle!"), "move-pm-system-oracle")

    def test_add_todo(self):
        from datetime import datetime
        now = datetime(2026, 6, 24, 12, 30)
        p = pmlib.add_item(self.store, "Write the skill", type="todo",
                           priority="high", assignee="grd", tags=["infra"],
                           due="2026-07-01", now=now)
        self.assertEqual(p, self.store / "todos" / "PM-1.md")
        item = pmlib.load_item(p)
        self.assertEqual(item["status"], "todo")
        self.assertEqual(item["priority"], "high")
        self.assertEqual(item["due"], "2026-07-01")
        self.assertEqual(item["created"], "2026-06-24T12:30")

    def test_add_event_dated_filename(self):
        p = pmlib.add_item(self.store, "FluidPrism demo", type="event", due="2026-06-30")
        self.assertEqual(p.parent.name, "events")
        self.assertTrue(p.name.startswith("2026-06-30-"))
        item = pmlib.load_item(p)
        self.assertEqual(item["date"], "2026-06-30")
        self.assertEqual(item["type"], "event")
