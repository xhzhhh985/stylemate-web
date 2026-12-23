"""Single-origin entry point for a built release behind HTTPS."""
from pathlib import Path

from fastapi import Depends, HTTPException
from starlette.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.images import upload_dir
from app.main import app
from app.readiness import check_storage

dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if not (dist / "index.html").is_file():
    raise RuntimeError("Build the frontend before starting app.site")


@app.get("/api/v1/ready", include_in_schema=False)
def ready(db=Depends(get_db)):
    try:
        check_storage(db.connection(), upload_dir)
    except (SQLAlchemyError, RuntimeError, OSError):
        raise HTTPException(503, "Storage unavailable") from None
    return {"status": "ready"}


@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
        "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    path = request.url.path
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith("/assets/") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response.headers["Cache-Control"] = "no-cache"
    return response


static = StaticFiles(directory=dist, html=True)
app.mount("/", GZipMiddleware(static, minimum_size=1024, compresslevel=5), name="frontend")
