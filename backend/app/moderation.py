"""Content review is limited to community copies. Private wardrobes are never queried."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select, update

from app.community import photo_urls
from app.models import CommunityOutfit as Post, PostComment, Review, UserProfile, User, WithdrawnImage
from app.wardrobe import DB, Owner

router = APIRouter(prefix="/api/v1", tags=["moderation"])


def require_admin(user: Owner):
    if not user.is_admin:
        raise HTTPException(403, "仅管理员可访问")
    return user


Admin = Annotated[User, Depends(require_admin)]


class Reason(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    reason: str = Field(min_length=1, max_length=200)
    commentId: int | None = Field(default=None, gt=0)


class Decision(Reason):
    action: Literal["hide", "restore", "dismiss"]


def target(db, post_id, comment_id):
    post = db.get(Post, post_id)
    comment = db.get(PostComment, comment_id) if comment_id else None
    if not post or (post.withdrawn and not post.moderation):
        raise HTTPException(404, "穿搭已撤回或删除")
    if comment_id and (not comment or comment.post_id != post_id or not comment.body):
        raise HTTPException(404, "评论不存在")
    return post, comment


@router.post("/community/outfits/{post_id}/reports", status_code=204)
def report(post_id: int, data: Reason, db: DB, user: Owner):
    post, comment = target(db, post_id, data.commentId)
    if post.withdrawn or (comment and comment.hidden):
        raise HTTPException(404, "内容不可用")
    if (comment or post).user_id == user.id:
        raise HTTPException(400, "不能举报自己的内容")
    if db.scalar(select(Review.id).where(Review.post_id == post.id, Review.comment_id == data.commentId,
                 Review.actor_id == user.id, Review.resolved.is_(False))):
        raise HTTPException(409, "已举报，等待处理")
    db.add(Review(actor_id=user.id, post_id=post.id, comment_id=data.commentId, action="report", reason=data.reason))
    db.commit()


@router.get("/admin/content")
def content(db: DB, user: Admin, section: Literal["reports", "posts", "comments", "history"],
            q: str = Query("", max_length=80), before: int | None = Query(None, gt=0)):
    accessible = or_(Post.withdrawn.is_(False), Post.moderation != "")
    pending = select(Review.id).join(Post, Post.id == Review.post_id).where(
        Review.resolved.is_(False), accessible)
    count = db.scalar(select(func.count()).select_from(pending.subquery()))
    if section in ("reports", "history"):
        key = Review.id
        query = (select(Review, Post, PostComment, UserProfile.nickname)
                 .outerjoin(Post, Post.id == Review.post_id)
                 .outerjoin(PostComment, (PostComment.id == Review.comment_id) & (PostComment.post_id == Post.id))
                 .join(UserProfile, UserProfile.user_id == Review.actor_id))
        if section == "reports":
            query = query.where(Review.id.in_(pending))
        else:
            query = query.where(Review.resolved.is_(True))
        if q:
            query = query.where(or_(Post.title.icontains(q, autoescape=True),
                                    Review.reason.icontains(q, autoescape=True)))
    elif section == "comments":
        key = PostComment.id
        query = (select(PostComment, Post, UserProfile.nickname).join(Post, Post.id == PostComment.post_id)
                 .join(UserProfile, UserProfile.user_id == PostComment.user_id)
                 .where(PostComment.body.is_not(None), accessible))
        if q:
            query = query.where(PostComment.body.icontains(q, autoescape=True))
    else:
        key = Post.id
        query = select(Post, UserProfile.nickname).join(UserProfile, UserProfile.user_id == Post.user_id).where(accessible)
        if q:
            query = query.where(or_(Post.title.icontains(q, autoescape=True), Post.description.icontains(q, autoescape=True)))
    if before:
        query = query.where(key < before)
    rows = db.execute(query.order_by(key.desc()).limit(21)).all()
    items = []
    for row in rows[:20]:
        log = comment = None
        if section in ("reports", "history"):
            log, post, comment, name = row
        elif section == "comments":
            comment, post, name = row
        else:
            post, name = row
        if post and post.withdrawn and not post.moderation:
            post = comment = None
        items.append(dict(id=row[0].id, actor=name, postId=post.id if post else None,
                          title=post.title if post else "内容已撤回或删除",
                          tags=post.topics.split() if post and not comment else [],
                          garments=[g.get("name") for g in post.garments] if post and not comment else [],
                          text=comment.body if comment else post.description if post else "",
                          images=list(filter(None, [post.image_url, *post.gallery, *(g.get("imageUrl") for g in post.garments)]))
                          if post and not post.withdrawn and not comment else [],
                          commentId=comment.id if comment else None,
                          hidden=comment.hidden if comment else bool(post and post.moderation),
                          action=log.action if log else None, reason=log.reason if log else None,
                          time=row[0].created_at))
    return dict(pending=count, items=items, hasMore=len(rows) > 20)


@router.post("/admin/content/{post_id}", status_code=204)
def decide(post_id: int, data: Decision, db: DB, user: Admin):
    db.execute(update(Post).where(Post.id == post_id).values(title=Post.title))
    post, comment = target(db, post_id, data.commentId)
    hide = data.action == "hide"
    if data.action != "dismiss":
        if (comment.hidden if comment else bool(post.moderation)) == hide:
            raise HTTPException(409, "内容状态已改变，请刷新")
        if comment:
            comment.hidden = hide
        else:
            post.moderation = data.reason if hide else ""
            if hide:
                post.withdrawn = True
                db.add_all(WithdrawnImage(post_id=post.id, url=url) for url in photo_urls(post))
            # Unlocking a post leaves it withdrawn until its owner republishes.
    handled = db.execute(update(Review).where(
        Review.post_id == post_id, Review.comment_id == data.commentId, Review.resolved.is_(False),
    ).values(resolved=True))
    if data.action == "dismiss" and not handled.rowcount:
        raise HTTPException(409, "举报已处理")
    db.add(Review(actor_id=user.id, post_id=post_id, comment_id=data.commentId,
                  reason=data.reason, action=data.action, resolved=True))
    db.commit()
