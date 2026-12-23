"""Run with python - inside the existing StyleMate container (alpha.45+)."""
from contextlib import closing, redirect_stdout
from pathlib import Path
import shutil
import sqlite3
import sys
import tarfile
from tempfile import TemporaryDirectory

from backup import engine, snapshot, upload_dir

if engine.dialect.name != "sqlite":
    raise RuntimeError("Only SQLite is supported")
source = Path(engine.url.database)
if not source.is_file() or not upload_dir.is_dir():
    raise RuntimeError("Missing database or uploads directory")

with TemporaryDirectory() as tmp:
    size = source.stat().st_size + sum(p.stat().st_size for p in upload_dir.iterdir())
    if shutil.disk_usage(tmp).free < 2 * size + 1024**3:
        raise RuntimeError("Insufficient space for backup plus 1 GiB reserve")
    dest = Path(tmp) / "snapshot"
    # Block changes to committed image references during the snapshot only.
    with closing(sqlite3.connect(source.as_uri() + "?mode=rw", uri=True, timeout=10)) as guard:
        guard.execute("BEGIN IMMEDIATE")
        with redirect_stdout(sys.stderr):
            snapshot(source, upload_dir, dest)
        guard.rollback()
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz") as archive:
        archive.add(dest, arcname="snapshot")
