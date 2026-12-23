"""Bound JSON bodies before FastAPI accumulates the full request."""
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


def body_limit(path: str) -> int:
    if path in {"/api/v1/auth/login", "/api/v1/auth/register"}:
        return 8192
    if path == "/api/v1/wardrobe/import":
        return 64 * 1024 * 1024
    # Cover, eight gallery entries and twelve item images, including base64 expansion.
    return 32 * 1024 * 1024


class RequestGuard:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        if scope["method"] not in {"GET", "HEAD", "OPTIONS"} and headers.get(b"sec-fetch-site") == b"cross-site":
            return await JSONResponse({"detail": "请从本站发起操作"}, 403)(scope, receive, send)
        remaining = body_limit(scope["path"].rstrip("/"))
        error = "提交内容过大，请减少图片数量或压缩后重试"
        length = headers.get(b"content-length", b"0")
        if not length.isdigit() or len(length) > 20 or int(length) > remaining:
            return await JSONResponse({"detail": error}, 413)(scope, receive, send)

        async def bounded_receive():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, error)
            return message

        await self.app(scope, bounded_receive, send)
