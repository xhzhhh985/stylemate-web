from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, selectinload

from app.auth import cookie_name, current_user
from app.database import get_db
from app.images import delete_image, image_response, image_url_prefix, store_image
from app.models import CommunityOutfit, Outfit, PostReaction, User, WithdrawnImage


router = APIRouter(prefix="/api/v1/community", tags=["community"])


class GarmentFields(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    category: str = Field(min_length=1, max_length=20)
    color: str = Field(min_length=1, max_length=20)
    season: str = Field(min_length=1, max_length=10)
    style: str = Field(min_length=1, max_length=30)
    tone: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    surface: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    imageUrl: str | None = Field(default=None, max_length=1_500_000)


class GarmentInput(GarmentFields):
    id: int


class OutfitFields(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    scene: str = Field(min_length=1, max_length=30)
    season: str = Field(min_length=1, max_length=10)
    color: str | None = Field(default=None, max_length=20)
    style: str | None = Field(default=None, max_length=30)
    description: str = Field(default="", max_length=300)
    imageUrl: str | None = Field(default=None, max_length=1_500_000)

    gallery: list[str] = Field(default_factory=list, max_length=8)
    tags: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, values):
        tags = [v.strip().lstrip("#") for v in values]
        if any(not tag or len(tag) > 20 or len(tag.split()) != 1 for tag in tags):
            raise ValueError("话题为 1 至 20 个字符")
        return list(dict.fromkeys(tags))

    @field_validator("gallery")
    @classmethod
    def valid_gallery(cls, values):
        if any(not v or len(v) > 1500000 for v in values):
            raise ValueError("无效的穿搭照片")
        return values

    @field_validator("title", "scene")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("内容不能为空")
        return value


class OutfitInput(OutfitFields):
    garments: list[GarmentInput] = Field(default_factory=list, max_length=12)


class PublicOutfit(BaseModel):
    id: int
    ownerId: int
    author: str
    authorAvatarUrl: str | None
    title: str
    scene: str
    season: str
    color: str | None
    style: str | None
    description: str
    imageUrl: str | None
    gallery: list[str]
    tags: list[str]
    garments: list[dict]
    createdAt: datetime
    moderation: str
    withdrawn: bool
    likes: int = 0


def public_outfit(outfit: CommunityOutfit) -> PublicOutfit:
    return PublicOutfit(
        id=outfit.id,
        ownerId=outfit.user_id,
        author=outfit.user.profile.nickname,
        authorAvatarUrl=outfit.user.profile.avatar_url,
        title=outfit.title,
        scene=outfit.scene,
        season=outfit.season,
        color=outfit.color,
        style=outfit.style,
        description=outfit.description,
        imageUrl=outfit.image_url,
        gallery=outfit.gallery, tags=outfit.topics.split(),
        garments=outfit.garments,
        createdAt=outfit.created_at,
        moderation=outfit.moderation,
        withdrawn=outfit.withdrawn,
    )


@router.post("/outfits", response_model=PublicOutfit, status_code=201)
def publish_outfit(body: OutfitInput, user: User = Depends(current_user), db: Session = Depends(get_db)) -> PublicOutfit:
    return save_public_copy(body, user, db)


def photo_urls(row: CommunityOutfit) -> set[str]:
    return {url for url in [row.image_url, *row.gallery, *(item.get("imageUrl") for item in row.garments)] if url}


def save_public_copy(body: OutfitInput, user: User, db: Session, source: Outfit | None = None,
                     *, target: CommunityOutfit | None = None) -> PublicOutfit:
    if body.gallery and not body.imageUrl:
        raise HTTPException(422, "请选择封面")
    if not body.imageUrl and len(body.garments) < 2:
        raise HTTPException(status_code=422, detail="请上传整套照片，或至少标注两件衣物")
    created_files: list[Path] = []
    try:
        image_url = store_image(body.imageUrl, created_files)
        garments = []
        for garment in body.garments:
            item = garment.model_dump()
            item["imageUrl"] = store_image(garment.imageUrl, created_files)
            garments.append(item)
        outfit = target or CommunityOutfit(user_id=user.id)
        old_urls = photo_urls(target) if target else set()
        for field, value in body.model_dump(exclude={"imageUrl", "garments", "tags", "gallery"}).items():
            setattr(outfit, field, value)
        outfit.gallery = [store_image(photo, created_files) for photo in body.gallery]
        outfit.topics = " ".join(body.tags)
        outfit.image_url = image_url
        outfit.garments = garments
        if target and target.withdrawn:
            db.execute(delete(WithdrawnImage).where(WithdrawnImage.post_id == target.id))
            db.add_all(WithdrawnImage(url=url, post_id=target.id) for url in photo_urls(target))
        db.add(outfit)
        if source is not None:
            db.flush()
            linked = db.execute(update(Outfit).where(
                Outfit.id == source.id, Outfit.user_id == user.id, Outfit.post_id.is_(None)
            ).values(post_id=outfit.id))
            if not linked.rowcount:
                raise HTTPException(409, "这套穿搭已发布或已删除")
        db.commit()
    except Exception:
        db.rollback()
        for path in created_files:
            path.unlink(missing_ok=True)
        raise
    for url in old_urls:
        delete_image(url)
    return public_outfit(outfit)


@router.get("/outfits", response_model=list[PublicOutfit])
def list_outfits(limit: int = Query(default=100, ge=1, le=100), before: int | None = None,
                 db: Session = Depends(get_db)) -> list[PublicOutfit]:
    filters = [CommunityOutfit.withdrawn.is_(False)]
    if before is not None:
        filters.append(CommunityOutfit.id < before)
    rows = db.scalars(
        select(CommunityOutfit)
        .where(*filters)
        .options(selectinload(CommunityOutfit.user).selectinload(User.profile))
        .order_by(CommunityOutfit.id.desc())
        .limit(limit)
    ).all()
    return posts_with_likes(db, rows)


def posts_with_likes(db: Session, rows) -> list[PublicOutfit]:
    posts = [public_outfit(row) for row in rows]
    counts = dict(db.execute(select(PostReaction.post_id, func.count()).where(
        PostReaction.kind == "like", PostReaction.post_id.in_([p.id for p in posts])
    ).group_by(PostReaction.post_id)).all())
    for post in posts:
        post.likes = counts.get(post.id, 0)
    return posts


@router.get("/images/{name}")
def get_image(name: str, db: Session = Depends(get_db), session_token: str | None = Cookie(None, alias=cookie_name)) -> FileResponse:
    url = image_url_prefix + name
    owner_id = db.scalar(select(CommunityOutfit.user_id).join(WithdrawnImage).where(WithdrawnImage.url == url))
    if owner_id is not None and (not session_token or current_user(session_token, db).id != owner_id):
        raise HTTPException(404, "图片不存在")
    response = image_response(name)
    response.headers["Cache-Control"] = "private, no-store"
    return response
