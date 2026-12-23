from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.ai_provider import provider_lifespan
from app.request_guard import RequestGuard
from app.inbox import router as inbox_router
from app.moderation import router as moderation_router
from app.auth import is_production, router as auth_router
from app.community import router as community_router
from app.comments import router as comments_router
from app.discovery import router as discovery_router
from app.post_management import router as management_router
from app.social import router as social_router
from app.wardrobe import router as wardrobe_router
from app.styling import router as styling_router
from app.trials import router as trials_router

app = FastAPI(
    title="StyleMate API",
    lifespan=provider_lifespan,
    version="0.2.0-alpha.45",
    openapi_url=None if is_production else "/openapi.json",
)


app.add_middleware(RequestGuard)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Never echo passwords, uploaded images or full form bodies on validation errors.
    messages = {
        "username": "用户名需为 3 至 30 位字母、数字或下划线",
        "nickname": "请填写不超过 50 个字符的昵称",
        "password": "密码长度需为 8 至 128 位",
    }
    location = exc.errors()[0]["loc"]
    message = messages.get(location[-1]) if location and request.url.path.startswith("/api/v1/auth/") else None
    return JSONResponse({"detail": message or "提交的内容格式或长度不符合要求，请检查后重试"}, status_code=422)


app.include_router(auth_router)
app.include_router(moderation_router)
app.include_router(inbox_router)
app.include_router(community_router)
app.include_router(comments_router)
app.include_router(discovery_router)
app.include_router(management_router)
app.include_router(wardrobe_router)
app.include_router(social_router)
app.include_router(styling_router)
app.include_router(trials_router)


@app.get("/api/v1/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
