import json
import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestReviewFixes(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()

    def tearDown(self):
        cleanup(self.store)

    def test_status_rejected_on_non_todo(self):
        pmlib.add_item(self.store, "a decision", type="decision")
        with self.assertRaises(ValueError):
            pmlib.set_status(self.store, "PM-1", "done")

    def test_load_item_normalizes_scalar_tags_to_list(self):
        p = self.store / "todos" / "PM-1.md"
        p.write_text("---\nid: PM-1\nstatus: todo\ntags:\nlinks:\n---\nx\n")
        item = pmlib.load_item(p)
        self.assertEqual(item["tags"], [])
        self.assertEqual(item["links"], [])

    def test_board_html_creates_views_dir_if_missing(self):
        (self.store / "views").rmdir()
        pmlib.add_item(self.store, "t", type="todo")
        pmlib.render_board_html(self.store)
        self.assertTrue((self.store / "views" / "board.html").exists())

    def test_hook_command_uses_pm_on_path(self):
        pmlib.init_store(self.store)
        settings = json.loads((self.store / ".claude" / "settings.json").read_text())
        cmd = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.assertIn("pm digest", cmd)
        self.assertNotIn("CLAUDE_PROJECT_DIR", cmd)


if __name__ == "__main__":
    unittest.main()
