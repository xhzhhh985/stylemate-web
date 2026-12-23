"""Private product trials. A product is shared only within one owner's selection."""
import hashlib

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.community import GarmentFields
from app.images import decode_image, validate_upload
from app.models import Garment, Outfit, TrialDraft, TrialItem, TrialOperation, TrialProduct
from app.wardrobe import DB, Owner, garment_details, owned, set_photo, snapshot

router = APIRouter(prefix="/api/v1/try-on", tags=["try-on"])


class Edit(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    itemIds: list[int] = Field(min_length=1, max_length=11)
    version: int = Field(default=1, ge=1)


class New(Edit):
    product: GarmentFields
    token: str = Field(min_length=8, max_length=64)


class Purchase(BaseModel):
    requestKey: str = Field(min_length=8, max_length=64)
    drafts: dict[int, int] = Field(max_length=100)
    linkId: int | None = Field(default=None, gt=0)


def active(db, user, draft_id):
    row = owned(db, TrialDraft, user, draft_id)
    if row.converted:
        raise HTTPException(409, "草稿已转为正式穿搭，请刷新")
    return row


def lock_product(db, user, product_id):
    # A write takes the SQLite writer lock as well as a PostgreSQL row lock.
    result = db.execute(update(TrialProduct).where(
        TrialProduct.id == product_id, TrialProduct.user_id == user.id
    ).values(token=TrialProduct.token))
    if not result.rowcount:
        raise HTTPException(404, "商品不存在")
    return db.get(TrialProduct, product_id, populate_existing=True)


def view(db, row):
    product = db.get(TrialProduct, row.product_id)
    base = "/api/v1/try-on"
    return dict(id=row.id, title=row.title, version=row.version, productId=product.id,
                purchased=product.purchased, linkedId=product.garment_id,
                product=dict(product.details, id=0, imageUrl=f"{base}/products/{product.id}/image"),
                items=[dict(i.details, id=i.garment_id or -(i.position+1),
                            imageUrl=f"{base}/drafts/{row.id}/images/{i.position}?v={row.version}" if i.photo else None)
                       for i in row.items])


def photo(data):
    if not data:
        raise HTTPException(404, "图片不存在")
    mime, raw = decode_image(data)
    return Response(raw, media_type="image/"+mime, headers={"Cache-Control": "private, no-store"})


@router.get("/products/{key}/image")
def product_photo(key: int, db: DB, user: Owner):
    return photo(owned(db, TrialProduct, user, key).photo)


@router.get("/drafts/{key}/images/{position}")
def item_photo(key: int, position: int, db: DB, user: Owner):
    row = active(db, user, key)
    return photo(next((i.photo for i in row.items if i.position == position), None))


@router.get("/drafts")
def listing(db: DB, user: Owner):
    rows = db.scalars(select(TrialDraft).where(
        TrialDraft.user_id == user.id, TrialDraft.converted.is_(False)).order_by(TrialDraft.id.desc()))
    return [view(db, row) for row in rows]


@router.get("/drafts/{key}")
def detail(key: int, db: DB, user: Owner):
    return view(db, active(db, user, key))


def fill(db, user, product, row, body):
    if not body.title.strip() or len(set(body.itemIds)) != len(body.itemIds):
        raise HTTPException(422, "请填写标题，单品不能重复")
    garments = [owned(db, Garment, user, key) for key in body.itemIds]
    categories = [product.details["category"]] + [g.details["category"] for g in garments]
    if len(set(categories)) != len(categories):
        raise HTTPException(422, "同一品类只能选择一件")
    row.title = body.title.strip()
    row.items = [TrialItem(position=i, garment_id=g.id, details=g.details, photo=g.photo)
                 for i, g in enumerate(garments)]


@router.post("/drafts", status_code=201)
def create(body: New, db: DB, user: Owner):
    if not body.product.imageUrl:
        raise HTTPException(422, "缺少商品图片")
    validate_upload(body.product.imageUrl)
    fields = garment_details(body.product)
    product = db.scalar(select(TrialProduct).where(
        TrialProduct.user_id == user.id, TrialProduct.token == body.token))
    try:
        if product:
            product = lock_product(db, user, product.id)
            if product.purchased or fields != product.details or product.photo != body.product.imageUrl:
                raise HTTPException(409, "商品已变更，请重新选图")
        else:
            product = TrialProduct(user_id=user.id, token=body.token, photo=body.product.imageUrl, details=fields)
            db.add(product)
            db.flush()
        row = TrialDraft(user_id=user.id, product_id=product.id)
        fill(db, user, product, row, body)
        db.add(row)
        db.flush()
        result = view(db, row)
        db.commit()
        return result
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "商品正在保存，请重试") from None


def writable(db, user, key, version):
    row = active(db, user, key)
    product = lock_product(db, user, row.product_id)
    db.refresh(row)
    if row.converted or row.version != version:
        raise HTTPException(409, "草稿已变化，请刷新后重试")
    return row, product


@router.put("/drafts/{key}")
def edit(key: int, body: Edit, db: DB, user: Owner):
    row, product = writable(db, user, key, body.version)
    fill(db, user, product, row, body)
    row.version += 1
    db.commit()
    return view(db, row)


def clean(db, product):
    db.flush()
    remaining = list(db.scalars(select(TrialDraft.id).where(
        TrialDraft.product_id == product.id, TrialDraft.converted.is_(False))))
    if not remaining:
        if product.purchased:
            product.photo = None
        else:
            db.delete(product)
    return remaining


@router.delete("/drafts/{key}", status_code=204)
def remove(key: int, version: int, db: DB, user: Owner):
    row, product = writable(db, user, key, version)
    db.delete(row)
    clean(db, product)
    db.commit()


@router.post("/products/{key}/purchase")
def purchase(key: int, body: Purchase, db: DB, user: Owner):
    product = lock_product(db, user, key)
    digest = hashlib.sha256(f"{key}:{body.model_dump_json()}".encode()).hexdigest()
    previous = db.get(TrialOperation, (user.id, body.requestKey))
    if previous:
        if previous.request_hash != digest:
            raise HTTPException(409, "该请求编号已使用")
        return previous.result
    if not product.photo:
        raise HTTPException(409, "已完成转换")
    if not product.purchased:
        garment = Garment(user_id=user.id, details=product.details)
        set_photo(garment, product.photo)
        db.add(garment)
        db.flush()
        product.garment_id = garment.id
        product.purchased = True
    else:
        if not product.garment_id and not body.linkId:
            raise HTTPException(409, "已购衣物已删除，请重新关联")
        garment = owned(db, Garment, user, product.garment_id or body.linkId)
        if garment.details["category"] != product.details["category"]:
            raise HTTPException(409, "请关联相同品类的衣物")
        product.garment_id = garment.id
    outfits = []
    for draft_id, version in body.drafts.items():
        row = active(db, user, draft_id)
        if row.product_id != key or row.version != version:
            raise HTTPException(409, "商品或草稿已变化，请刷新")
        if any(not i.garment_id or i.garment_id == garment.id for i in row.items):
            raise HTTPException(409, "请先替换已删除或重复的单品")
        details = dict(title=row.title, scene="日常", season=garment.details["season"],
                       style=garment.details["style"], color=garment.details["color"], description="")
        look = Outfit(user_id=user.id, details=details)
        look.items = [snapshot(0, garment.id, garment.details, garment.photo, garment.id)]
        for i in row.items:
            owned(db, Garment, user, i.garment_id)
            look.items.append(snapshot(i.position + 1, i.garment_id, i.details, i.photo, i.garment_id))
        db.add(look)
        db.flush()
        row.converted, row.outfit_id = True, look.id
        row.items = []
        outfits.append(look.id)
    result = dict(garmentId=garment.id, outfitIds=outfits, remaining=clean(db, product))
    db.add(TrialOperation(user_id=user.id, token=body.requestKey, request_hash=digest, result=result))
    db.commit()
    return result

