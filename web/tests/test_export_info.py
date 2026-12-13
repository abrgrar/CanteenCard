import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app


class ExportInfoTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        exports = root / "exports"
        exports.mkdir()
        (exports / "transactions-2026-11.csv").write_bytes(b"sample")
        (root / "private.csv").write_bytes(b"private")
        (exports / "link.csv").symlink_to(root / "private.csv")
        self.enterContext(patch("app.EXPORT_DIR", exports))
        self.enterContext(patch("app.query", return_value=[]))
        self.enterContext(patch("app.log"))
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session.update(user_id=1, role="admin", csrf_token="fixture")

    def lookup(self, name):
        return self.client.post("/admin/export-info", data={"name": name, "csrf_token": "fixture"})

    @patch("app.subprocess.run")
    def test_metadata_uses_no_subprocess(self, run):
        response = self.lookup("transactions-2026-11.csv")
        self.assertIn(b"transactions-2026-11.csv: 6 bytes, modified", response.data)
        run.assert_not_called()

    def test_only_local_regular_files_are_visible(self):
        for name in ("../private.csv", "link.csv", "missing.csv", ""):
            with self.subTest(name=name):
                response = self.lookup(name)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(b"bytes, modified", response.data)
