from typing import Literal

from fastapi import APIRouter, Cookie, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.auth import cookie_name, current_user
from app.inbox import notify
from app.models import Notice
from app.models import CommunityOutfit, Follow, PostReaction, User, UserProfile
from app.wardrobe import DB, Owner

router = APIRouter(prefix="/api/v1/community", tags=["community"])


class Identity(BaseModel):
    id: int
    nickname: str
    avatarUrl: str | None


class Profile(Identity):
    published: int
    likes: int
    followers: int
    following: int
    isFollowing: bool
    followsYou: bool


class People(BaseModel):
    items: list[Identity]
    hasMore: bool


def active_profile(db: DB, author_id: int):
    profile = db.scalar(select(UserProfile).join(User).where(User.id == author_id, User.is_active.is_(True)))
    if not profile:
        raise HTTPException(404, "用户不存在或已停用")
    return profile


def relations(user_id: int, direction: str):
    source, target = Follow.follower_id, Follow.author_id
    if direction == "followers":
        source, target = target, source
    return (select(User.id).join(Follow, target == User.id)
            .where(source == user_id, User.is_active.is_(True)))


@router.get("/authors/{author_id}", response_model=Profile)
def profile(author_id: int, db: DB, response: Response, token: str | None = Cookie(None, alias=cookie_name)):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        viewer = current_user(token, db) if token else None
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        viewer = None
    person = active_profile(db, author_id)
    published = select(CommunityOutfit.id).where(
        CommunityOutfit.user_id == author_id, CommunityOutfit.withdrawn.is_(False))
    likes = select(func.count()).select_from(PostReaction).where(
        PostReaction.kind == "like", PostReaction.post_id.in_(published))

    def count(query):
        return db.scalar(select(func.count()).select_from(query.subquery()))

    return Profile(
        id=author_id, nickname=person.nickname, avatarUrl=person.avatar_url,
        published=count(published), likes=db.scalar(likes),
        following=count(relations(author_id, "following")), followers=count(relations(author_id, "followers")),
        isFollowing=bool(viewer and db.get(Follow, (viewer.id, author_id))),
        followsYou=bool(viewer and db.get(Follow, (author_id, viewer.id))),
    )


@router.get("/me/connections/{direction}", response_model=People)
def people(direction: Literal["followers", "following"], db: DB, user: Owner,
           before: int | None = Query(None, gt=0), limit: int = Query(20, ge=1, le=50)):
    query = select(UserProfile).where(UserProfile.user_id.in_(relations(user.id, direction)))
    if before:
        query = query.where(UserProfile.user_id < before)
    rows = db.scalars(query.order_by(UserProfile.user_id.desc()).limit(limit + 1)).all()
    return People(items=[Identity(id=row.user_id, nickname=row.nickname, avatarUrl=row.avatar_url)
                         for row in rows[:limit]], hasMore=len(rows) > limit)


@router.put("/authors/{author_id}/follow", status_code=204)
def follow(author_id: int, db: DB, user: Owner):
    if author_id == user.id:
        raise HTTPException(400, "不能关注自己")
    active_profile(db, author_id)
    key = (user.id, author_id)
    if db.get(Follow, key):
        return
    notify(db, author_id, user.id, "follow")
    db.add(Follow(follower_id=user.id, author_id=author_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if not db.get(Follow, key):
            raise


@router.delete("/authors/{author_id}/follow", status_code=204)
def unfollow(author_id: int, db: DB, user: Owner):
    db.execute(delete(Notice).where(Notice.actor_id == user.id, Notice.recipient_id == author_id, Notice.kind == "follow"))
    db.execute(delete(Follow).where(Follow.follower_id == user.id, Follow.author_id == author_id))
    db.commit()
