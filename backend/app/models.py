from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("username", name="uq_users_username"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    community_outfits: Mapped[list["CommunityOutfit"]] = relationship(back_populates="user")


class UserProfile(Base):
    __tablename__ = "user_profiles"
    __table_args__ = (
        CheckConstraint("height_cm BETWEEN 50 AND 250", name="ck_user_profiles_height_cm"),
        CheckConstraint("weight_kg BETWEEN 10 AND 300", name="ck_user_profiles_weight_kg"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    nickname: Mapped[str] = mapped_column(String(50), nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    height_cm: Mapped[int | None] = mapped_column(Integer)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    wardrobe_imports: Mapped[dict] = mapped_column(JSON, default=dict, server_default="{}")
    preferred_styles: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list, server_default="[]")

    user: Mapped[User] = relationship(back_populates="profile")


class CommunityOutfit(Base):
    __tablename__ = "community_outfits"

    gallery: Mapped[list] = mapped_column(JSON, default=list, server_default="[]")
    topics: Mapped[str] = mapped_column(String(120), default="", server_default="")
    moderation: Mapped[str] = mapped_column(String(200), default="", server_default="")
    withdrawn: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(50), nullable=False)
    scene: Mapped[str] = mapped_column(String(30), nullable=False)
    season: Mapped[str] = mapped_column(String(10), nullable=False)
    color: Mapped[str | None] = mapped_column(String(20))
    style: Mapped[str | None] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    image_url: Mapped[str | None] = mapped_column(String(500))
    garments: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.current_timestamp())

    user: Mapped[User] = relationship(back_populates="community_outfits")


class PrivatePhoto:
    # Avoid loading photo data for list requests.
    photo: Mapped[str | None] = mapped_column(deferred=True)
    photo_key: Mapped[str | None] = mapped_column(String(32), index=True)


class Garment(PrivatePhoto, Base):
    __tablename__ = "garments"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    details: Mapped[dict] = mapped_column(JSON)


class Outfit(PrivatePhoto, Base):
    __tablename__ = "outfits"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    details: Mapped[dict] = mapped_column(JSON)
    post_id: Mapped[int | None] = mapped_column(ForeignKey("community_outfits.id", ondelete="SET NULL"))
    gallery: Mapped[list["OutfitPhoto"]] = relationship(
        order_by="OutfitPhoto.position", cascade="all, delete-orphan", lazy="selectin"
    )
    items: Mapped[list["OutfitItem"]] = relationship(
        order_by="OutfitItem.position", cascade="all, delete-orphan", lazy="selectin"
    )


class OutfitPhoto(PrivatePhoto, Base):
    __tablename__ = "outfit_photos"
    outfit_id: Mapped[int] = mapped_column(ForeignKey("outfits.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)


class OutfitItem(PrivatePhoto, Base):
    __tablename__ = "outfit_items"

    outfit_id: Mapped[int] = mapped_column(ForeignKey("outfits.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    garment_id: Mapped[int | None] = mapped_column(ForeignKey("garments.id", ondelete="SET NULL"))
    snapshot: Mapped[dict] = mapped_column(JSON)


class PostReaction(Base):
    __tablename__ = "post_reactions"

    post_id: Mapped[int] = mapped_column(ForeignKey("community_outfits.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), primary_key=True)


class WithdrawnImage(Base):
    __tablename__ = "withdrawn_images"

    url: Mapped[str] = mapped_column(String(500), primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("community_outfits.id", ondelete="CASCADE"), index=True)


class PostComment(Base):
    __tablename__ = "post_comments"
    __table_args__ = (Index("ix_comments_thread", "post_id", "root_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("community_outfits.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    root_id: Mapped[int | None] = mapped_column(ForeignKey("post_comments.id", ondelete="CASCADE"))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("post_comments.id", ondelete="SET NULL"))
    hidden: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    body: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp())


class Follow(Base):
    __tablename__ = "follows"
    __table_args__ = (
        CheckConstraint("follower_id <> author_id", name="ck_follow_not_self"),
        Index("ix_follows_author", "author_id", "follower_id"),
    )

    follower_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class Notice(Base):
    __tablename__ = "notices"
    __table_args__ = (Index("ix_inbox", "recipient_id", "id"), {"sqlite_autoincrement": True})

    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    post_id: Mapped[int | None] = mapped_column(ForeignKey("community_outfits.id", ondelete="CASCADE"))
    comment_id: Mapped[int | None] = mapped_column(ForeignKey("post_comments.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(12))
    seen: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp())


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    post_id: Mapped[int | None] = mapped_column(ForeignKey("community_outfits.id", ondelete="SET NULL"))
    comment_id: Mapped[int | None] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(String(200))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp())


class TrialProduct(Base):
    __tablename__ = "try_on_products"
    __table_args__ = (UniqueConstraint("user_id", "token"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token: Mapped[str] = mapped_column(String(64))
    details: Mapped[dict] = mapped_column(JSON)
    photo: Mapped[str | None] = mapped_column(deferred=True)
    purchased: Mapped[bool] = mapped_column(default=False)
    garment_id: Mapped[int | None] = mapped_column(ForeignKey("garments.id", ondelete="SET NULL"))


class TrialDraft(Base):
    __tablename__ = "try_on_drafts"
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("try_on_products.id"))
    title: Mapped[str] = mapped_column(String(50))
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    converted: Mapped[bool] = mapped_column(default=False)
    outfit_id: Mapped[int | None] = mapped_column(ForeignKey("outfits.id", ondelete="SET NULL"))
    items: Mapped[list["TrialItem"]] = relationship(
        order_by="TrialItem.position", cascade="all, delete-orphan", lazy="selectin")


class TrialItem(Base):
    __tablename__ = "try_on_items"
    draft_id: Mapped[int] = mapped_column(ForeignKey("try_on_drafts.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    garment_id: Mapped[int | None] = mapped_column(ForeignKey("garments.id", ondelete="SET NULL"))
    details: Mapped[dict] = mapped_column(JSON)
    photo: Mapped[str | None] = mapped_column(deferred=True)


class TrialOperation(Base):
    __tablename__ = "try_on_operations"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    result: Mapped[dict] = mapped_column(JSON)

