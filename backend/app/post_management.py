from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from app.community import OutfitFields, PublicOutfit, photo_urls, posts_with_likes, public_outfit
from app.images import delete_image, read_public_photo, store_image
from app.inbox import notify
from app.models import Notice, Review
from app.models import CommunityOutfit, Outfit, PostComment, PostReaction, WithdrawnImage
from app.wardrobe import DB, Look, Owner, outfit_view, owned, selected_items, set_look, snapshot

router = APIRouter(prefix="/api/v1/community", tags=["community"])
Kind = Literal["like", "favorite"]


class Visibility(BaseModel):
    withdrawn: bool


class Library(BaseModel):
    posts: list[PublicOutfit]
    likes: list[int] = Field(default_factory=list)
    favorites: list[int] = Field(default_factory=list)


@router.get("/me", response_model=Library)
def library(db: DB, user: Owner):
    posts = db.scalars(select(CommunityOutfit).where(
        CommunityOutfit.user_id == user.id
    ).order_by(CommunityOutfit.id.desc()))
    result = Library(posts=posts_with_likes(db, posts))
    reactions = db.scalars(select(PostReaction).join(CommunityOutfit).where(
        PostReaction.user_id == user.id, CommunityOutfit.withdrawn.is_(False)
    ))
    for reaction in reactions:
        target = result.likes if reaction.kind == "like" else result.favorites
        target.append(reaction.post_id)
    return result


@router.patch("/outfits/{post_id}", response_model=PublicOutfit)
def edit_post(post_id: int, body: Look, db: DB, user: Owner):
    row = owned(db, CommunityOutfit, user, post_id)
    old_urls = photo_urls(row)
    created: list[Path] = []
    try:
        if body.itemIds is not None:
            originals = {item["id"]: item for item in row.garments}
            garments = []
            for item in selected_items(db, user, body.itemIds, originals):
                if isinstance(item, dict):
                    garments.append(item)
                else:
                    garments.append(dict(item.details, id=item.id, imageUrl=store_image(item.photo, created)))
            row.garments = garments
        if "imageUrl" in body.model_fields_set and body.imageUrl != row.image_url:
            row.image_url = body.imageUrl if body.imageUrl in old_urls else store_image(body.imageUrl, created)
        if "gallery" in body.model_fields_set:
            row.gallery = [url if url in old_urls else store_image(url, created) for url in body.gallery]
        if row.gallery and not row.image_url:
            raise HTTPException(422, "请选择封面")
        if "tags" in body.model_fields_set:
            row.topics = " ".join(body.tags)
        if not row.image_url and len(row.garments) < 2:
            raise HTTPException(422, "请上传整套照片，或选择至少两件不同的衣物")
        for field, value in body.model_dump(exclude={"imageUrl", "itemIds", "tags", "gallery"}, exclude_unset=True).items():
            setattr(row, field, value)
        new_urls = photo_urls(row)
        if row.withdrawn:
            db.execute(delete(WithdrawnImage).where(
                WithdrawnImage.post_id == post_id, WithdrawnImage.url.in_(old_urls - new_urls)
            ))
            db.add_all(WithdrawnImage(url=url, post_id=post_id) for url in new_urls - old_urls)
        db.commit()
    except Exception:
        db.rollback()
        for path in created:
            path.unlink(missing_ok=True)
        raise
    for url in old_urls - new_urls:
        delete_image(url)
    return public_outfit(row)


@router.put("/outfits/{post_id}/visibility", response_model=PublicOutfit)
def visibility(post_id: int, body: Visibility, db: DB, user: Owner):
    row = owned(db, CommunityOutfit, user, post_id)
    if row.moderation:
        raise HTTPException(409, "该帖已下架，需由管理员解除限制")
    if row.withdrawn == body.withdrawn:
        return public_outfit(row)
    row.withdrawn = body.withdrawn
    if row.withdrawn:
        db.add_all(WithdrawnImage(url=url, post_id=post_id) for url in photo_urls(row))
    else:
        db.execute(delete(WithdrawnImage).where(WithdrawnImage.post_id == post_id))
    db.commit()
    return public_outfit(row)


@router.delete("/outfits/{post_id}", status_code=204)
def delete_post(post_id: int, db: DB, user: Owner):
    row = owned(db, CommunityOutfit, user, post_id)
    photos = photo_urls(row)
    db.execute(update(Outfit).where(Outfit.post_id == post_id).values(post_id=None))
    db.execute(update(Review).where(Review.post_id == post_id).values(post_id=None, resolved=True))
    db.execute(delete(Notice).where(Notice.post_id == post_id))
    db.execute(delete(PostComment).where(PostComment.post_id == post_id))
    db.execute(delete(PostReaction).where(PostReaction.post_id == post_id))
    db.execute(delete(WithdrawnImage).where(WithdrawnImage.post_id == post_id))
    db.delete(row)
    db.commit()
    for url in photos:
        delete_image(url)


@router.post("/outfits/{post_id}/save")
def save_to_wardrobe(post_id: int, db: DB, user: Owner):
    # Lock the post before checking for an existing private copy, including on SQLite.
    locked = db.execute(update(CommunityOutfit).where(
        CommunityOutfit.id == post_id, CommunityOutfit.user_id == user.id
    ).values(title=CommunityOutfit.title))
    if not locked.rowcount:
        raise HTTPException(404, "发布记录不存在")
    existing = db.scalar(select(Outfit).where(Outfit.user_id == user.id, Outfit.post_id == post_id))
    if existing:
        return outfit_view(existing, user)
    post = owned(db, CommunityOutfit, user, post_id)
    row = Outfit(user_id=user.id, post_id=post.id)
    for i, garment in enumerate(post.garments):
        details = {k: v for k, v in garment.items() if k not in ("id", "imageUrl")}
        row.items.append(snapshot(i, None, details, read_public_photo(garment.get("imageUrl")), -(i + 1)))
    set_look(row, OutfitFields(
        title=post.title, scene=post.scene, season=post.season, style=post.style, color=post.color,
        description=post.description, imageUrl=read_public_photo(post.image_url),
        tags=post.topics.split(), gallery=[read_public_photo(url) for url in post.gallery],
    ))
    db.add(row)
    db.commit()
    return outfit_view(row, user)


@router.put("/outfits/{post_id}/reactions/{kind}", status_code=204)
def react(post_id: int, kind: Kind, db: DB, user: Owner):
    post = db.get(CommunityOutfit, post_id)
    if not post or post.withdrawn:
        raise HTTPException(404, "穿搭已撤回或删除")
    key = (post_id, user.id, kind)
    if not db.get(PostReaction, key):
        notify(db, post.user_id, user.id, kind, post_id)
        db.add(PostReaction(post_id=post_id, user_id=user.id, kind=kind))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if not db.get(PostReaction, key):
                raise


@router.delete("/outfits/{post_id}/reactions/{kind}", status_code=204)
def undo(post_id: int, kind: Kind, db: DB, user: Owner):
    db.execute(delete(Notice).where(Notice.actor_id == user.id, Notice.post_id == post_id, Notice.kind == kind))
    db.execute(delete(PostReaction).where(
        PostReaction.user_id == user.id, PostReaction.post_id == post_id, PostReaction.kind == kind
    ))
    db.commit()
