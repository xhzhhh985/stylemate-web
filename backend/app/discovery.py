"""Public discovery queries. Apply filters before limiting, including garment snapshots."""
import re
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, Query
from pydantic import BaseModel
from sqlalchemy import JSON, and_, exists, func, or_, select, type_coerce
from sqlalchemy.orm import Session, contains_eager

from app.auth import cookie_name, current_user
from app.community import PublicOutfit, public_outfit
from app.database import get_db
from app.models import CommunityOutfit as Post, Follow, PostReaction, User, UserProfile

router = APIRouter(prefix="/api/v1/community", tags=["community"])


class Feed(BaseModel):
    items: list[PublicOutfit]
    total: int
    hasMore: bool


def garment_matches(db: Session, term: str, *keys: str):
    # Both databases expand JSON arrays; ordinary text casts can hide escaped Chinese.
    expand = func.json_array_elements if db.get_bind().dialect.name == "postgresql" else func.json_each
    items = expand(Post.garments).table_valued("value")
    item = type_coerce(items.c.value, JSON)
    return exists(select(1).select_from(items).where(or_(*[
        item[key].as_string().icontains(term, autoescape=True) for key in keys
    ])).correlate(Post))


@router.get("/feed", response_model=Feed)
def feed(
    q: str = Query("", max_length=100),
    style: str = "", season: str = "", color: str = "", category: str = "",
    sort: Literal["latest", "likes"] = "latest",
    author: int | None = None, favorites: bool = False, following: bool = False,
    before: int | None = Query(None, gt=0), beforeLikes: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    token: str | None = Cookie(None, alias=cookie_name),
    db: Session = Depends(get_db),
) -> Feed:
    filters = [Post.withdrawn.is_(False)]
    if author is not None:
        filters.append(Post.user_id == author)
    if following or favorites:
        user = current_user(token, db)
    if following:
        filters.append(Post.user_id.in_(select(Follow.author_id).join(
            User, User.id == Follow.author_id
        ).where(Follow.follower_id == user.id, User.is_active.is_(True))))
    if favorites:
        filters.append(Post.id.in_(select(PostReaction.post_id).where(
            PostReaction.user_id == user.id, PostReaction.kind == "favorite"
        )))
    if style:
        filters.append(or_(Post.style.contains(style, autoescape=True), Post.scene.contains(style, autoescape=True)))
    if season:
        filters.append(or_(Post.season.contains(season, autoescape=True), Post.season == "四季"))
    if color:
        filters.append(or_(Post.color.contains(color, autoescape=True), garment_matches(db, color, "color")))
    if category:
        filters.append(garment_matches(db, category, "category"))
    fields = [Post.topics, Post.title, Post.description, Post.scene, Post.season, Post.style, Post.color, UserProfile.nickname]
    q = q.lstrip("#")
    q = re.sub(r"([白黑绿蓝棕灰红黄紫粉橙米])色", r"\1", q)
    for term in re.sub(r"([春夏秋冬])[季天]", r"\1", q).split():
        filters.append(or_(
            *(field.icontains(term, autoescape=True) for field in fields),
            garment_matches(db, term, "name", "category", "color", "style", "season"),
        ))
    query = select(Post).join(Post.user).join(User.profile).where(*filters)
    total = db.scalar(select(func.count()).select_from(query.with_only_columns(Post.id).subquery()))
    # Reuse the author join and avoid pulling any credentials into the feed.
    query = query.options(
        contains_eager(Post.user).load_only(User.id)
        .contains_eager(User.profile).load_only(UserProfile.nickname, UserProfile.avatar_url)
    )
    if sort == "likes":
        counts = (select(PostReaction.post_id, func.count().label("n"))
                  .where(PostReaction.kind == "like").group_by(PostReaction.post_id).subquery())
        likes = func.coalesce(counts.c.n, 0)
        query = query.outerjoin(counts, counts.c.post_id == Post.id).order_by(likes.desc())
        if before is not None:
            query = query.where(or_(likes < beforeLikes, and_(likes == beforeLikes, Post.id < before)))
    else:
        # The reactions primary key starts with post_id. Only count the visible page.
        likes = select(func.count()).where(
            PostReaction.post_id == Post.id, PostReaction.kind == "like"
        ).correlate(Post).scalar_subquery()
        if before is not None:
            query = query.where(Post.id < before)
    rows = db.execute(query.add_columns(likes).order_by(Post.id.desc()).limit(limit + 1)).all()
    items = []
    for row, count in rows[:limit]:
        post = public_outfit(row)
        post.likes = count
        items.append(post)
    return Feed(items=items, total=total, hasMore=len(rows) > limit)
