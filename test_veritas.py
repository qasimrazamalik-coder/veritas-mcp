import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from veritas import verify

class VeritasTests(unittest.TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.commit = "a" * 40
        self.document = {"commit":self.commit, "checks":[{"id":"AC-1","file":"check.txt","sha256":hashlib.sha256(b"verified\n").hexdigest()}]}
        (self.root/"check.txt").write_bytes(b"verified\n")
        for name in ("manifest.json","receipt.json"):
            self.save(name)
    def save(self, name):
        (self.root/name).write_text(json.dumps(self.document))
    def status(self, expected=None):
        return verify(self.root, self.commit if expected is None else expected)["status"]
    def test_match(self):
        self.assertEqual(self.status(), "pass")
    def test_commit(self):
        self.assertEqual(self.status("b"*40), "stale")
        self.assertEqual(self.status("a"*8), "fail")
    def test_missing(self):
        (self.root/"check.txt").unlink()
        self.assertEqual(self.status(), "missing")
        (self.root/"receipt.json").unlink()
        self.assertEqual(self.status(), "missing")
    def test_mismatch(self):
        (self.root/"check.txt").write_text("changed")
        self.assertEqual(self.status(), "fail")
    def test_extra_acceptance_id(self):
        self.document["checks"].append({**self.document["checks"][0],"id":"AC-2"})
        self.save("receipt.json")
        self.assertEqual(self.status(), "fail")
    def test_missing_acceptance_id(self):
        self.document["checks"].append({**self.document["checks"][0],"id":"AC-2"})
        self.save("manifest.json")
        self.assertEqual(self.status(), "missing")
    def test_invalid_json(self):
        (self.root/"receipt.json").write_text('{"commit":"a","commit":"b"}')
        self.assertEqual(self.status(), "fail")
    def test_path_escape(self):
        self.document["checks"][0]["file"] = "../check.txt"
        self.save("manifest.json")
        self.save("receipt.json")
        self.assertEqual(self.status(), "fail")
    def test_symlink(self):
        (self.root/"check.txt").rename(self.root/"real")
        (self.root/"check.txt").symlink_to("real")
        self.assertEqual(self.status(), "fail")
    def test_oversized(self):
        (self.root/"receipt.json").write_bytes(b" "*65537)
        self.assertEqual(self.status(), "fail")

if __name__ == "__main__":
    unittest.main()
