from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import current_user
from app.community import (
    GarmentFields, GarmentInput, OutfitFields, OutfitInput, PublicOutfit, save_public_copy,
)
from app.database import get_db
from app.images import decode_image, validate_upload
from app.models import TrialDraft, TrialItem, TrialProduct, CommunityOutfit, Garment, Outfit, OutfitItem, OutfitPhoto, PrivatePhoto, User, UserProfile

router = APIRouter(prefix="/api/v1", tags=["wardrobe"])
DB = Annotated[Session, Depends(get_db)]


def account(user: User = Depends(current_user), x_stylemate_user: int | None = Header(None)) -> User:
    if x_stylemate_user is not None and user.id != x_stylemate_user:
        raise HTTPException(409, "账号已切换，请刷新页面")
    return user


Owner = Annotated[User, Depends(account)]


class Look(OutfitFields):
    itemIds: list[int] | None = Field(default=None, max_length=12)


class LookUpdate(Look):
    syncPostId: int | None = Field(default=None, gt=0)


class OldLook(OutfitFields):
    garments: list[GarmentInput] = Field(default_factory=list)
    id: int
    serverId: int | None = None


class Legacy(BaseModel):
    garments: list[GarmentInput]
    outfits: list[OldLook]


def owned(db, model, owner, record_id):
    row = db.scalar(select(model).where(model.id == record_id, model.user_id == owner.id))
    if not row:
        raise HTTPException(404, "记录不存在或已删除")
    return row


def photo_url(row: PrivatePhoto):
    return f"/api/v1/wardrobe/images/{row.photo_key}" if row.photo_key else None


def set_photo(row: PrivatePhoto, data: str | None):
    if data and data == photo_url(row):
        return
    if data:
        validate_upload(data)
    row.photo = data or None
    row.photo_key = uuid4().hex if data else None


@router.get("/wardrobe/images/{key}")
def private_image(key: str, db: DB, user: Owner):
    for model in (Garment, Outfit, OutfitItem, OutfitPhoto):
        query = select(model.photo).where(model.photo_key == key)
        if model in (OutfitItem, OutfitPhoto):
            query = query.join(Outfit).where(Outfit.user_id == user.id)
        else:
            query = query.where(model.user_id == user.id)
        data = db.scalar(query)
        if data:
            mime, content = decode_image(data)
            return Response(content, media_type=f"image/{mime}", headers={"Cache-Control": "private, no-store"})
    raise HTTPException(404, "图片不存在")


def garment_view(row):
    return dict(row.details, id=row.id, imageUrl=photo_url(row))


def outfit_view(row, user):
    return dict(
        row.details, id=row.id, imageUrl=photo_url(row), gallery=[photo_url(p) for p in row.gallery], author=user.profile.nickname,
        serverId=row.post_id, published=row.post_id is not None,
        garments=[dict(item.snapshot, imageUrl=photo_url(item)) for item in row.items],
    )


def garment_details(body):
    if not body.name.strip() or body.category not in ("上衣", "下装", "连衣裙", "鞋子", "外套", "配饰"):
        raise HTTPException(422, "请填写衣物名称并选择有效品类")
    return body.model_dump(include=set(GarmentFields.model_fields) - {"imageUrl"})


def set_garment(row, body):
    row.details = garment_details(body)
    set_photo(row, body.imageUrl)


@router.get("/garments")
def garments(db: DB, user: Owner):
    query = select(Garment).where(Garment.user_id == user.id).order_by(Garment.id.desc())
    return [garment_view(row) for row in db.scalars(query)]


@router.get("/garments/{record_id}")
def garment(record_id: int, db: DB, user: Owner):
    return garment_view(owned(db, Garment, user, record_id))


@router.post("/garments", status_code=201)
def add_garment(body: GarmentFields, db: DB, user: Owner):
    row = Garment(user_id=user.id)
    set_garment(row, body)
    db.add(row)
    db.commit()
    return garment_view(row)


@router.put("/garments/{record_id}")
def edit_garment(record_id: int, body: GarmentFields, db: DB, user: Owner):
    row = owned(db, Garment, user, record_id)
    set_garment(row, body)
    db.commit()
    return garment_view(row)


@router.delete("/garments/{record_id}", status_code=204)
def delete_garment(record_id: int, db: DB, user: Owner):
    row = owned(db, Garment, user, record_id)
    for model in (OutfitItem, TrialProduct, TrialItem):
        db.execute(update(model).where(model.garment_id == row.id).values(garment_id=None))
    db.delete(row)
    db.commit()


def snapshot(position, garment_id, details, photo, snapshot_id):
    item = OutfitItem(position=position, garment_id=garment_id, snapshot=dict(details, id=snapshot_id))
    set_photo(item, photo)
    return item


def set_look(row, body):
    row.details = body.model_dump(include=set(OutfitFields.model_fields) - {"imageUrl", "gallery"})
    existing = {photo_url(p): p for p in [row, *row.gallery] if p.photo_key}

    def resolve(url):
        return existing[url].photo if url in existing else url

    if body.gallery and not body.imageUrl:
        raise HTTPException(422, "请选择封面")
    photos = [resolve(url) for url in body.gallery]
    if body.imageUrl != photo_url(row):
        set_photo(row, resolve(body.imageUrl))
    if "gallery" in body.model_fields_set:
        row.gallery = [OutfitPhoto(position=i) for i in range(len(photos))]
        for record, data in zip(row.gallery, photos):
            set_photo(record, data)
    elif not row.photo_key:
        row.gallery = []
    if not row.photo_key and len(row.items) < 2:
        raise HTTPException(422, "请上传整套照片，或选择至少两件不同的衣物")


def selected_items(db, user, ids, originals):
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "不能重复选择同一件衣物")
    # Original snapshots are scoped to this look, including retired or imported items.
    for key in ids:
        if key in originals:
            yield originals[key]
        else:
            yield owned(db, Garment, user, key)


def save_look(db, user, row, body, target=None):
    if body.itemIds is not None:
        originals = {item.snapshot["id"]: item for item in row.items}
        items = []
        for position, item in enumerate(selected_items(db, user, body.itemIds, originals)):
            if isinstance(item, OutfitItem):
                items.append(OutfitItem(position=position, garment_id=item.garment_id,
                                        snapshot=item.snapshot, photo=item.photo, photo_key=item.photo_key))
            else:
                items.append(snapshot(position, item.id, item.details, item.photo, item.id))
        row.items = items
    set_look(row, body)
    db.add(row)
    if target is None:
        db.commit()
    else:
        # Both updates share one database transaction and one public file cleanup path.
        save_public_copy(public_payload(row), user, db, target=target)
    return outfit_view(row, user)


@router.get("/outfits")
def outfits(db: DB, user: Owner):
    query = select(Outfit).where(Outfit.user_id == user.id).order_by(Outfit.id.desc())
    return [outfit_view(row, user) for row in db.scalars(query)]


@router.get("/outfits/{record_id}")
def outfit(record_id: int, db: DB, user: Owner):
    return outfit_view(owned(db, Outfit, user, record_id), user)


@router.post("/outfits", status_code=201)
def add_outfit(body: Look, db: DB, user: Owner):
    return save_look(db, user, Outfit(user_id=user.id), body)


@router.put("/outfits/{record_id}")
def edit_outfit(record_id: int, body: LookUpdate, db: DB, user: Owner):
    row = owned(db, Outfit, user, record_id)
    target = None
    if body.syncPostId is not None:
        if row.post_id != body.syncPostId:
            raise HTTPException(409, "关联发布已改变，请刷新后重试或仅保存私人穿搭")
        target = owned(db, CommunityOutfit, user, row.post_id)
    return save_look(db, user, row, body, target)


@router.delete("/outfits/{record_id}", status_code=204)
def delete_outfit(record_id: int, db: DB, user: Owner):
    row = owned(db, Outfit, user, record_id)
    db.execute(update(TrialDraft).where(TrialDraft.outfit_id == row.id).values(outfit_id=None))
    db.delete(row)
    db.commit()


@router.post("/outfits/{record_id}/publish", response_model=PublicOutfit, status_code=201)
def publish(record_id: int, db: DB, user: Owner):
    row = owned(db, Outfit, user, record_id)
    if row.post_id is not None:
        raise HTTPException(409, "这套穿搭已发布")
    return save_public_copy(public_payload(row), user, db, row)


def public_payload(row: Outfit) -> OutfitInput:
    if len(row.items) > 12:
        raise HTTPException(422, "社区穿搭最多支持 12 件衣物，请先调整私人穿搭")
    return OutfitInput(**row.details, imageUrl=row.photo, gallery=[p.photo for p in row.gallery], garments=[
        GarmentInput(**item.snapshot, imageUrl=item.photo) for item in row.items
    ])


@router.post("/wardrobe/import")
def import_legacy(body: Legacy, db: DB, user: Owner):
    # Serialize imports per account, including on SQLite, before checking old IDs.
    db.execute(update(UserProfile).where(UserProfile.user_id == user.id)
               .values(wardrobe_imports=UserProfile.wardrobe_imports))
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id)
                        .execution_options(populate_existing=True))
    seen = dict(profile.wardrobe_imports)
    before = len(seen)
    for old in reversed(body.garments):
        key = f"g:{old.id}"
        if key not in seen:
            garment = Garment(user_id=user.id)
            set_garment(garment, old)
            db.add(garment)
            db.flush()
            seen[key] = garment.id
    for look in reversed(body.outfits):
        key = f"o:{look.id}"
        if key in seen:
            continue
        row = Outfit(user_id=user.id)
        if look.serverId:
            row.post_id = db.scalar(select(CommunityOutfit.id).where(
                CommunityOutfit.id == look.serverId, CommunityOutfit.user_id == user.id
            ))
        for i, old in enumerate(look.garments):
            gid = seen.get(f"g:{old.id}")
            source = db.get(Garment, gid) if gid else None
            linked = gid if source and source.user_id == user.id else None
            row.items.append(snapshot(i, linked, garment_details(old), old.imageUrl, linked or -(i + 1)))
        set_look(row, look)
        db.add(row)
        db.flush()
        seen[key] = row.id
    profile.wardrobe_imports = seen
    db.commit()
    return {"imported": len(seen) - before}
