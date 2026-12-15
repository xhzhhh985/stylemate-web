"""Comments are public only while the associated community post is visible."""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import aliased

from app.inbox import notify
from app.models import Notice, Review
from app.models import CommunityOutfit as Post, PostComment as Comment, UserProfile
from app.wardrobe import DB, Owner

router = APIRouter(prefix="/api/v1/community/outfits/{post_id}/comments", tags=["community"])


class NewComment(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    body: str = Field(min_length=1, max_length=300)
    parentId: int | None = Field(default=None, gt=0)


class Entry(BaseModel):
    id: int
    authorId: int | None
    author: str | None
    avatar: str | None
    body: str | None
    createdAt: datetime
    replyTo: str | None
    replyCount: int


class Page(BaseModel):
    items: list[Entry]
    total: int
    hasMore: bool


def require_public(db: DB, post_id: int, *, writing: bool = False):
    visible = (Post.id == post_id, Post.withdrawn.is_(False))
    # Serialize writes with withdrawal and deletion, including on SQLite.
    if writing:
        found = db.execute(update(Post).where(*visible).values(title=Post.title)).rowcount
    else:
        found = db.scalar(select(Post.id).where(*visible))
    if not found:
        raise HTTPException(404, "穿搭已撤回或删除")


@router.get("", response_model=Page)
def comments(post_id: int, db: DB, root: int | None = Query(None, gt=0),
             before: int | None = Query(None, gt=0), limit: int = Query(20, ge=1, le=50)):
    require_public(db, post_id)
    live = (Comment.post_id == post_id, Comment.body.is_not(None), Comment.hidden.is_(False))
    total = db.scalar(select(func.count()).select_from(Comment).where(*live))
    counts = (select(Comment.root_id, func.count().label("n"))
              .where(*live, Comment.root_id.is_not(None)).group_by(Comment.root_id).subquery())
    parent = aliased(Comment)
    target = aliased(UserProfile)
    query = (select(Comment, UserProfile, target.nickname, counts.c.n)
             .join(UserProfile, UserProfile.user_id == Comment.user_id)
             .outerjoin(counts, counts.c.root_id == Comment.id)
             .outerjoin(parent, (parent.id == Comment.parent_id) & parent.body.is_not(None) & parent.hidden.is_(False))
             .outerjoin(target, target.user_id == parent.user_id)
             .where(Comment.post_id == post_id, Comment.root_id == root,
                    or_(Comment.body.is_not(None) & Comment.hidden.is_(False), counts.c.n > 0)))
    if before:
        query = query.where(Comment.id < before)
    rows = db.execute(query.order_by(Comment.id.desc()).limit(limit + 1)).all()
    entries = []
    for row, profile, nickname, count in rows[:limit]:
        deleted = row.body is None or row.hidden
        created = row.created_at
        entries.append(Entry(
            id=row.id, authorId=None if deleted else row.user_id,
            author=None if deleted else profile.nickname, avatar=None if deleted else profile.avatar_url,
            body=None if deleted else row.body, createdAt=created if created.tzinfo else created.replace(tzinfo=timezone.utc),
            replyTo=(nickname or "已删除的评论") if row.parent_id else None, replyCount=count or 0,
        ))
    return Page(items=entries, total=total, hasMore=len(rows) > limit)


@router.post("", status_code=201)
def create(post_id: int, data: NewComment, db: DB, user: Owner):
    require_public(db, post_id, writing=True)
    root = None
    if data.parentId:
        parent = db.get(Comment, data.parentId)
        if not parent or parent.post_id != post_id or parent.body is None or parent.hidden:
            raise HTTPException(404, "原评论已删除或不存在，请取消回复后重试")
        root = parent.root_id or parent.id
    row = Comment(post_id=post_id, user_id=user.id, body=data.body, root_id=root, parent_id=data.parentId)
    db.add(row)
    db.flush()
    notify(db, parent.user_id if data.parentId else db.get(Post, post_id).user_id,
           user.id, "reply" if data.parentId else "comment", post_id, row.id)
    result = {"id": row.id, "rootId": root}
    db.commit()
    return result


@router.delete("/{comment_id}", status_code=204)
def remove(post_id: int, comment_id: int, db: DB, user: Owner):
    require_public(db, post_id, writing=True)
    # Erase text while keeping the thread intact for other participants.
    result = db.execute(update(Comment).where(
        Comment.id == comment_id, Comment.post_id == post_id,
        Comment.user_id == user.id, Comment.body.is_not(None),
    ).values(body=None))
    if not result.rowcount:
        raise HTTPException(404, "评论不存在或无权删除")
    db.execute(update(Review).where(Review.comment_id == comment_id).values(resolved=True))
    db.execute(delete(Notice).where(Notice.comment_id == comment_id))
    db.commit()
