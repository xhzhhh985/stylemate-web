import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest

from backup import snapshot, restore


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = dict(os.environ, APP_ENV="production", AI_MODE="off",
                        AUTH_SECRET_KEY=secrets.token_hex(32))
        self.storage(self.root)

    def storage(self, root):
        self.env.update(DATABASE_URL="sqlite:///" + (root / "stylemate.db").as_posix(),
                        STYLEMATE_UPLOAD_DIR=str(root / "uploads"))

    def run_python(self, *args, **kwargs):
        return subprocess.run([sys.executable, *args], cwd=Path(__file__).resolve().parents[1],
                              env=self.env, timeout=40, **kwargs)

    def test_required_secret(self):
        for value in ("", "short", " " * 40):
            self.env["AUTH_SECRET_KEY"] = value
            result = self.run_python("-c", "import app.auth", capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"AUTH_SECRET_KEY", result.stderr)

    def test_backup_and_recovery(self):
        self.run_python("-m", "alembic", "upgrade", "head", check=True)
        self.run_python("-c", """
from app.main import app
from fastapi.testclient import TestClient
from app.images import upload_dir
from app.database import engine
from app.readiness import check_storage
with engine.connect() as connection:
    check_storage(connection, upload_dir)
with TestClient(app, base_url='https://testserver') as client:
    result = client.post('/api/v1/auth/register', json=dict(username='demo', nickname='Demo', password='sample-password'))
    result.raise_for_status()
    assert 'Secure' in result.headers['set-cookie']
    assert client.get('/docs').status_code == 404
    client.get('/api/v1/auth/me').raise_for_status()
""", check=True)
        images = self.root / "uploads"
        (images / "sample.png").write_bytes(b"test-data")
        archive, restored = self.root / "archive", self.root / "restored"
        snapshot(self.root / "stylemate.db", images, archive)
        restore(archive, restored)
        self.assertEqual((restored / "uploads/sample.png").read_bytes(), b"test-data")
        self.storage(restored)
        self.run_python("-c", """
from app.main import app
from fastapi.testclient import TestClient
with TestClient(app, base_url='https://testserver') as client:
    client.post('/api/v1/auth/login', json=dict(username='demo', password='sample-password')).raise_for_status()
""", check=True)
        with self.assertRaises(FileExistsError):
            restore(archive, restored)
        (archive / "uploads/sample.png").write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            restore(archive, self.root / "corrupt")
