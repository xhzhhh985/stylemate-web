"""Offline SQLite snapshot. Restore only to a new directory."""
import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import shutil
import sqlite3

from app.database import engine
from app.images import upload_dir


def validate(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Broken foreign keys")
        db.execute("SELECT id FROM users LIMIT 1")


def snapshot(source, images, target):
    if not source.is_file() or target.resolve().is_relative_to(images.resolve()):
        raise ValueError("Check source and destination")
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        dest = target / "stylemate.db"
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(dest)) as copy:
                original.backup(copy)
        validate(dest)
        if images.exists():
            if any(p.is_symlink() or not p.is_file() for p in images.iterdir()):
                raise ValueError("Expected a flat directory of image files")
            shutil.copytree(images, target / "uploads")
        else:
            (target / "uploads").mkdir()
        (target / "SHA256SUMS").write_text(checksums(target), encoding="utf8")
    except Exception:
        print("Incomplete output, do not use:", target)
        raise


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def checksums(root):
    paths = [root / "stylemate.db", *sorted((root / "uploads").iterdir())]
    return "".join(f"{digest(p)}  {p.relative_to(root).as_posix()}\n" for p in paths)


def restore(source, target):
    if checksums(source) != (source / "SHA256SUMS").read_text(encoding="utf8"):
        raise ValueError("Backup checksum mismatch")
    snapshot(source / "stylemate.db", source / "uploads", target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--restore", type=Path, help="Source backup folder")
    args = parser.parse_args()
    if args.restore:
        restore(args.restore, args.destination)
    else:
        if engine.dialect.name != "sqlite":
            parser.error("Use database-native backups for non-SQLite storage")
        snapshot(Path(engine.url.database), upload_dir, args.destination)
    print("Verified:", args.destination)
