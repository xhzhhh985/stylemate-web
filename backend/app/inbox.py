from datetime import timezone

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select, update

from app.community import posts_with_likes
from app.models import CommunityOutfit as Post, Notice, PostComment, UserProfile
from app.wardrobe import DB, Owner

router = APIRouter(prefix="/api/v1/community", tags=["community"])


def notify(db, recipient, actor, kind, post=None, comment=None):
    if recipient != actor:
        db.add(Notice(recipient_id=recipient, actor_id=actor, kind=kind, post_id=post, comment_id=comment))


def visible(user_id):
    return (Notice.recipient_id == user_id,
            or_(Notice.comment_id.is_(None), Notice.comment_id.in_(
                select(PostComment.id).where(PostComment.hidden.is_(False), PostComment.body.is_not(None)))),
            or_(Notice.post_id.is_(None),
            Notice.post_id.in_(select(Post.id).where(Post.withdrawn.is_(False)))))


@router.get("/inbox")
def inbox(db: DB, user: Owner, before: int | None = Query(None, gt=0), countOnly: bool = False):
    filters = visible(user.id)
    unread = db.scalar(select(func.count()).select_from(Notice).where(*filters, Notice.seen.is_(False)))
    if countOnly:
        return {"unread": unread}
    query = (select(Notice, UserProfile.nickname, Post.title, PostComment.body)
             .join(UserProfile, UserProfile.user_id == Notice.actor_id)
             .outerjoin(Post, Post.id == Notice.post_id)
             .outerjoin(PostComment, PostComment.id == Notice.comment_id).where(*filters))
    if before:
        query = query.where(Notice.id < before)
    rows = db.execute(query.order_by(Notice.id.desc()).limit(21)).all()
    items = []
    for n, author, title, body in rows[:20]:
        anonymous = n.kind == "favorite"
        items.append(dict(id=n.id, actorId=None if anonymous else n.actor_id, kind=n.kind,
                          author="有人" if anonymous else author, title=title, postId=n.post_id,
                          body=body, seen=n.seen, createdAt=n.created_at if n.created_at.tzinfo
                          else n.created_at.replace(tzinfo=timezone.utc)))
    return dict(unread=unread, items=items, hasMore=len(rows) > 20)


@router.put("/inbox/read", status_code=204)
def mark_read(db: DB, user: Owner, notice: int | None = Query(None, gt=0)):
    query = update(Notice).where(*visible(user.id))
    if notice:
        query = query.where(Notice.id == notice)
    db.execute(query.values(seen=True))
    db.commit()


@router.get("/outfits/{post_id}")
def linked_post(post_id: int, db: DB):
    row = db.get(Post, post_id)
    if not row or row.withdrawn:
        raise HTTPException(404, "穿搭已撤回或删除")
    return posts_with_likes(db, [row])[0]
