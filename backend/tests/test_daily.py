from pathlib import Path
import os
import runpy
import sqlite3
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from backup import restore

ROOT = Path(__file__).resolve().parents[2]
daily = runpy.run_path(str(ROOT / "scripts/backup-daily.py"))


class DailyBackupTest(unittest.TestCase):
    def test_snapshot_restore_retention_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            db = root / "stylemate.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
            conn.execute("INSERT INTO users VALUES (1)")
            conn.commit()
            conn.close()
            uploads = root / "uploads"
            uploads.mkdir()
            (uploads / "photo.png").write_bytes(b"photo")
            folder = root / "archives"
            folder.mkdir()
            for i in range(7):
                (folder / f"daily-2026120{i+1}T000000000000Z.tar.gz").touch()
            manual = folder / "manual.tar.gz"
            manual.touch()
            with self.assertRaises(ValueError):
                daily["save"](folder, [sys.executable, "-c",
                    "import tarfile,sys;tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz').close()"])
            self.assertEqual(len(list(folder.iterdir())), 8)
            with patch.dict(os.environ, DATABASE_URL="sqlite:///" + db.as_posix(),
                            STYLEMATE_UPLOAD_DIR=str(uploads), PYTHONPATH=str(ROOT / "backend")):
                daily["save"](folder, [sys.executable, "-"])
            self.assertTrue(manual.exists())
            self.assertEqual(len(list(folder.glob("daily-*"))), 7)
            archive = next(p for p in folder.iterdir() if p.stat().st_size)
            with tarfile.open(archive) as data:
                for item in data:
                    if item.isfile():
                        dest = root / item.name
                        dest.parent.mkdir(exist_ok=True, parents=True)
                        dest.write_bytes(data.extractfile(item).read())
            restore(root / "snapshot", root / "restored")
            self.assertEqual((root / "restored/uploads/photo.png").read_bytes(), b"photo")
            conn = sqlite3.connect(root / "restored/stylemate.db")
            self.assertEqual(conn.execute("SELECT id FROM users").fetchone(), (1,))
            conn.close()
