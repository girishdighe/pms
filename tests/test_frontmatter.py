import unittest
import pmlib


class TestFrontmatter(unittest.TestCase):
    def test_parse_basic(self):
        text = "---\nid: PM-1\nstatus: todo\ntags: [infra, plane]\n---\nbody line\n"
        meta, body = pmlib.parse_frontmatter(text)
        self.assertEqual(meta["id"], "PM-1")
        self.assertEqual(meta["status"], "todo")
        self.assertEqual(meta["tags"], ["infra", "plane"])
        self.assertEqual(body.strip(), "body line")

    def test_round_trip(self):
        meta = {"id": "PM-2", "title": "x", "tags": ["a", "b"], "links": []}
        body = "hello\n\n- [ ] step"
        text = pmlib.dump_frontmatter(meta, body)
        meta2, body2 = pmlib.parse_frontmatter(text)
        self.assertEqual(meta2["id"], "PM-2")
        self.assertEqual(meta2["tags"], ["a", "b"])
        self.assertEqual(meta2["links"], [])
        self.assertEqual(body2.strip(), body.strip())

    def test_no_frontmatter_raises(self):
        with self.assertRaises(ValueError):
            pmlib.parse_frontmatter("just text, no fences")
