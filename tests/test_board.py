import unittest
import pmlib
from tests.helpers import make_temp_store, cleanup


class TestBoard(unittest.TestCase):
    def setUp(self):
        self.store = make_temp_store()
        pmlib.add_item(self.store, "todo one", type="todo")
        pmlib.set_status(self.store, "PM-1", "in_progress")
        pmlib.add_item(self.store, "todo two", type="todo")

    def tearDown(self):
        cleanup(self.store)

    def test_render_board_has_columns_and_ids(self):
        out = pmlib.render_board(self.store)
        self.assertIn("IN_PROGRESS", out.upper())
        self.assertIn("PM-1", out)
        self.assertIn("PM-2", out)

    def test_render_html_writes_file(self):
        html = pmlib.render_board_html(self.store)
        self.assertIn("<html", html.lower())
        self.assertIn("PM-1", html)
        self.assertTrue((self.store / "views" / "board.html").exists())
