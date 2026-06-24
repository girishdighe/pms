import json, unittest, tempfile, shutil
from pathlib import Path
import pmlib


class TestInit(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="pminit_"))

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_init_creates_tree_and_hook(self):
        pmlib.init_store(self.d)
        for sub in ("todos", "decisions", "events", "notes", "views"):
            self.assertTrue((self.d / sub).is_dir())
        self.assertTrue((self.d / ".pmroot").exists())
        self.assertEqual((self.d / "counter.txt").read_text().strip(), "0")
        self.assertIn("board.html", (self.d / ".gitignore").read_text())
        settings = json.loads((self.d / ".claude" / "settings.json").read_text())
        self.assertIn("SessionStart", settings["hooks"])
