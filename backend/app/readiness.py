"""Deployment checks shared by the CLI and the readiness probe."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.database import Base
from app import models  # register mapped tables


def check_storage(connection, uploads: Path):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    expected = ScriptDirectory.from_config(config).get_heads()
    current = MigrationContext.configure(connection).get_current_heads()
    if not expected or set(current) != set(expected):
        raise RuntimeError("Run alembic upgrade head")
    if set(Base.metadata.tables) - set(inspect(connection).get_table_names()):
        raise RuntimeError("Missing database tables")
    uploads.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=uploads) as probe:
        probe.write(b"ok")
        probe.flush()
