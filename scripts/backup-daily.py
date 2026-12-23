"""Run on the Linux host. Only publish a completed, verified archive."""
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path("/var/backups/stylemate")


def verify(path):
    files = {}
    manifest = []
    with tarfile.open(path, "r|gz") as archive:
        for entry in archive:
            if entry.isdir() and entry.name in ("snapshot", "snapshot/uploads"):
                continue
            if not entry.isfile() or not re.fullmatch(
                r"snapshot/(stylemate\.db|SHA256SUMS|uploads/[\w.-]+)", entry.name
            ):
                raise ValueError("Unexpected archive entry")
            name = entry.name.removeprefix("snapshot/")
            with archive.extractfile(entry) as stream:
                if name == "SHA256SUMS":
                    manifest = stream.read().decode().splitlines()
                else:
                    digest = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                    files[name] = digest.hexdigest()
    if "stylemate.db" not in files or sorted(manifest) != sorted(
        f"{value}  {key}" for key, value in files.items()
    ):
        raise ValueError("Incomplete backup or checksum mismatch")


def save(folder, command):
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target = folder / f"daily-{stamp}.tar.gz"
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        with path.open("wb") as out, (ROOT / "scripts/backup-container.py").open("rb") as script:
            subprocess.run(command, stdin=script, stdout=out, cwd=ROOT, check=True, timeout=1800)
            out.flush()
            os.fsync(out.fileno())
        verify(path)
        path.rename(target)
    finally:
        path.unlink(missing_ok=True)
    older = sorted(p for p in folder.iterdir() if p != target and
                   re.fullmatch(r"daily-\d{8}T\d{12}Z\.tar\.gz", p.name))
    for old in older[:-6]:
        old.unlink()
    print("Verified:", target, target.stat().st_size, "bytes")


if __name__ == "__main__":
    save(OUTPUT, ["docker", "compose", "--env-file", ".env.production",
                  "exec", "-T", "stylemate", "python", "-"])
