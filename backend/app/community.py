from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.auth import current_user
from app.database import get_db
from app.images import image_response, store_image
from app.models import CommunityOutfit, Outfit, User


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
    garments: list[dict]
    createdAt: datetime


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
        garments=outfit.garments,
        createdAt=outfit.created_at,
    )


@router.post("/outfits", response_model=PublicOutfit, status_code=201)
def publish_outfit(body: OutfitInput, user: User = Depends(current_user), db: Session = Depends(get_db)) -> PublicOutfit:
    return save_public_copy(body, user, db)


def save_public_copy(body: OutfitInput, user: User, db: Session, source: Outfit | None = None) -> PublicOutfit:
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
        outfit = CommunityOutfit(
            user_id=user.id,
            title=body.title,
            scene=body.scene,
            season=body.season,
            color=body.color,
            style=body.style,
            description=body.description,
            image_url=image_url,
            garments=garments,
        )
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
    return public_outfit(outfit)


@router.get("/outfits", response_model=list[PublicOutfit])
def list_outfits(limit: int = Query(default=100, ge=1, le=100), db: Session = Depends(get_db)) -> list[PublicOutfit]:
    rows = db.scalars(
        select(CommunityOutfit)
        .options(selectinload(CommunityOutfit.user).selectinload(User.profile))
        .order_by(CommunityOutfit.id.desc())
        .limit(limit)
    ).all()
    return [public_outfit(row) for row in rows]


@router.get("/images/{name}")
def get_image(name: str) -> FileResponse:
    return image_response(name)
