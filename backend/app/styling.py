import base64
import json
from io import BytesIO
from typing import Literal

from fastapi import APIRouter, HTTPException
from starlette.concurrency import run_in_threadpool
from PIL import Image, ImageOps
from pydantic import BaseModel, Field, field_validator

from app.ai_provider import ask, mode
from app.images import decode_image
from app.models import Garment, UserProfile
from app.wardrobe import DB, Owner, owned

router = APIRouter(prefix="/api/v1/ai", tags=["styling"])
Category = Literal["上衣", "下装", "外套", "鞋子", "连衣裙", "配饰"]
Color = Literal["绿", "白", "蓝", "红", "灰", "棕", "黑", "米", "卡其", "藏青", "粉", "紫", "黄", "橙", "酒红", "驼", "军绿", "浅蓝", "深灰"]
Season = Literal["春", "夏", "秋", "冬", "四季"]
Style = Literal["休闲", "通勤", "运动", "简约", "复古", "甜美", "正式"]


class Preferences(BaseModel):
    height: int | None = Field(default=None, ge=50, le=250)
    weight: float | None = Field(default=None, ge=10, le=300, multiple_of=0.1)
    styles: list[Style] = Field(default_factory=list, max_length=7)


@router.get("/preferences")
def preferences(user: Owner, db: DB):
    row = db.get(UserProfile, user.id)
    return Preferences(height=row.height_cm, weight=row.weight_kg, styles=row.preferred_styles)


@router.put("/preferences")
def save_preferences(body: Preferences, user: Owner, db: DB):
    row = db.get(UserProfile, user.id)
    row.height_cm, row.weight_kg = body.height, body.weight
    row.preferred_styles = list(dict.fromkeys(body.styles))
    db.commit()
    return preferences(user, db)


class Photo(BaseModel):
    image: str = Field(max_length=1_500_000)
    purpose: Literal["garment", "product"]


class Tags(BaseModel):
    status: Literal["ok", "multiple", "unknown"]
    name: str = Field(default="", max_length=50)
    category: Category | None = None
    color: Color | None = None
    seasons: list[Season] = Field(default_factory=list, max_length=4)
    style: Style | None = None


def sanitized_image(data):
    mime, raw = decode_image(data)
    try:
        with Image.open(BytesIO(raw), formats=[mime.upper()]) as img:
            if img.width * img.height > 16_000_000:
                raise ValueError
            img.thumbnail((1024, 1024))
            clean = ImageOps.exif_transpose(img).convert("RGB")
            clean.info.clear()
            buffer = BytesIO()
            clean.save(buffer, "JPEG", quality=85)
            return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "图片损坏或像素过大，请换图") from None


@router.get("/mode")
def status(user: Owner):
    return {"mode": mode()}


@router.post("/identify")
async def identify(body: Photo, user: Owner):
    return await identify_image(body, user.id)


class GuestProductPhoto(Photo):
    purpose: Literal["product"]


@router.post("/guest/identify")
async def guest_identify(body: GuestProductPhoto):
    return await identify_image(body, 0)


async def identify_image(body: Photo, uid: int):
    image = await run_in_threadpool(sanitized_image, body.image)
    source, tags = await ask(
        uid, "识别单件服饰。多件返回status=multiple，非服饰返回unknown。"
        "单件返回status=ok，name简短中文名，category上衣/下装/外套/鞋子/连衣裙/配饰，"
        "color绿/白/蓝/红/灰/棕/黑/米/卡其/藏青/粉/紫/黄/橙/酒红/驼/军绿/浅蓝/深灰，seasons数组可多选春/夏/秋/冬或四季，"
        "style休闲/通勤/运动/简约/复古/甜美/正式。不确定的字段省略。",
        "识别这张图", Tags, dict(status="ok", category="外套", name="示例绿色外套",
                                color="绿", seasons=["春", "秋"], style="休闲"), image)
    return dict(source=source, tags=tags)



class Prompt(BaseModel):
    text: str = Field(min_length=1, max_length=180)


class Intent(BaseModel):
    valid: bool
    category: Category | None = None
    color: Color | None = None
    season: Season | None = None
    style: Style | None = None
    scene: str | None = Field(default=None, min_length=1, max_length=24)


class ParsedIntent(Intent):
    """Keep usable fields if the provider offers multiple suggestions for one slot."""

    @field_validator("category", "color", "season", "style", "scene", mode="before")
    @classmethod
    def normalize_optional_field(cls, value):
        if isinstance(value, list):
            return value[0] if len(value) == 1 else None
        return value or None


@router.post("/intent")
async def interpret(body: Prompt, user: Owner):
    return await parse_prompt(body, user.id)


@router.post("/guest/intent")
async def guest_intent(body: Prompt):
    return await parse_prompt(body, 0)


async def parse_prompt(body: Prompt, uid: int):
    source, parsed = await ask(uid, "这是穿搭助手，用户可以只说活动安排。出去玩、出游对应旅行，逛街、散步对应日常，聚餐对应聚会。仅有场景也有效。无关、矛盾、无法满足或问候返回valid=false，"
        "否则valid=true，仅填明确条件，不推测未提及的颜色季节。可选字段：category上衣/下装/连衣裙/外套/鞋子/配饰，"
        "color黑/白/绿/红/棕/灰/蓝/米/卡其/藏青/粉/紫/黄/橙/酒红/驼/军绿/浅蓝/深灰，season春/夏/秋/冬/四季，style休闲/通勤/运动/简约/复古/甜美/正式，"
        "scene为实际活动的简短中文名称，不限于固定列表，保留上学、参加婚礼等具体场景，最多24字。每个可选字段只能是单个字符串，禁止数组。未明确要求的品类、风格、颜色、季节一律省略。"
        '例如去看画展返回{"valid":true,"scene":"看画展"}。', body.text, ParsedIntent, {"valid": True}, deadline=4)
    return dict(source=source, intent=parsed)


class ProductTags(BaseModel):
    category: Category
    color: Color
    season: str = Field(pattern="^(四季|[春夏秋冬]{1,4})$")
    style: Style


class RankRequest(BaseModel):
    looks: list[list[int]] = Field(min_length=1, max_length=8)
    required: list[int] = Field(default_factory=list, max_length=12)
    target: Intent
    product: ProductTags | None = None


class Choice(BaseModel):
    index: int = Field(ge=0, le=7)
    advice: str = Field(default="", max_length=150)
    reason: Literal["色彩呼应", "风格一致", "层次搭配", "场景适配", "季节协调"]


class Ranking(BaseModel):
    picks: list[Choice] = Field(min_length=1, max_length=3)


def shared_seasons(tags):
    seasons = set("春夏秋冬")
    for tag in tags:
        if tag["season"] != "四季":
            seasons.intersection_update(tag["season"])
    return seasons


def advice_for(choice, tags, target):
    advice = choice.advice.strip()
    valid = shared_seasons(tags)
    if target.season and target.season != "四季":
        valid.intersection_update(target.season)
    mentioned = set(advice).intersection("春夏秋冬")
    if advice and mentioned <= valid and ("四季" not in advice or len(valid) == 4):
        return advice
    if mentioned or "四季" in advice:
        pieces = "、".join(g["color"] + "色" + g["category"] for g in tags[:3])
        return pieces + "可在" + "".join(s for s in "春夏秋冬" if s in valid) + "季一起穿。"
    return explanation(choice.reason, tags, target)


def explanation(reason, tags, target):
    colors = [g["color"] for g in tags]
    if reason == "色彩呼应" and len(set(colors)) < len(colors):
        return next(c for c in colors if colors.count(c) > 1) + "色在多件单品中呼应。"
    if reason == "风格一致" and len({g["style"] for g in tags}) == 1:
        return "整套延续" + tags[0]["style"] + "风格。"
    if reason == "层次搭配" and any(g["category"] == "外套" for g in tags):
        return "外套叠穿，方便随温度调整层次。"
    if reason == "场景适配" and target.scene:
        return "根据你的" + target.scene + "需求优先推荐这套。"
    season = "".join(s for s in "春夏秋冬" if s in shared_seasons(tags))
    if len(season) == 4:
        season = "四季"
    return "单品季节一致，适合" + season + ("季" if season != "四季" else "") + "穿着。"


@router.post("/rank")
async def rank(body: RankRequest, user: Owner, db: DB):
    options = collect_options(body, lambda key: owned(db, Garment, user, key).details)
    preferred = preferences(user, db).styles
    uid = user.id
    db.rollback()  # Release the read transaction before waiting for the provider.
    return await rank_options(uid, body.target, options, preferred)


class GuestRankRequest(RankRequest):
    garments: dict[int, ProductTags] = Field(max_length=96)


@router.post("/guest/rank")
async def guest_rank(body: GuestRankRequest):
    # Guest IDs belong to the browser. Never resolve them against private records.
    def guest_tags(key):
        if key not in body.garments or key <= 0:
            raise HTTPException(422, "演示单品信息不完整")
        return body.garments[key].model_dump()

    return await rank_options(0, body.target, collect_options(body, guest_tags))


def collect_options(body, get_tags):
    target = body.target
    options = []
    for ids in body.looks:
        if not 1 <= len(ids) <= 12 or len(set(ids)) != len(ids) or not set(body.required).issubset(ids):
            raise HTTPException(422, "所选单品不完整")
        tags = []
        for key in ids:
            if key == 0 and body.product:
                tags.append(body.product.model_dump())
            else:
                details = get_tags(key)
                tags.append({k: details[k] for k in ProductTags.model_fields})
        cats = {g["category"] for g in tags}
        valid_base = (not cats.intersection({"上衣", "下装"}) if "连衣裙" in cats
                      else {"上衣", "下装"} <= cats)
        seasons = shared_seasons(tags)
        fits = any((not target.color or g["color"] == target.color)
                   and (not target.category or g["category"] == target.category) for g in tags)
        if (not target.valid or not fits or not valid_base or len(cats) != len(ids)
                or (body.product and 0 not in ids) or not seasons
                or (target.season and target.season != "四季" and target.season not in seasons)
                or (target.style and not any(g["style"] == target.style for g in tags))):
            raise HTTPException(422, "搭配不满足条件，请重新筛选")
        options.append(tags)
    return options


async def rank_options(uid, target, options, preferred=()):
    prompt = json.dumps(dict(target=target.model_dump(), looks=options, preferred_styles=preferred), ensure_ascii=False)
    source, result = await ask(uid, '按需求给候选穿搭排序，同等条件优先偏好风格，取前3套，不足3套全部返回，不重复。返回{"picks":'
        '[{"index":0,"reason":"季节协调","advice":"搭配建议"}]}，index从0开始，reason仅限色彩呼应/风格一致/层次搭配/场景适配/季节协调。'
        'advice用25到60字中文，结合该套至少两件真实单品的颜色和品类、场合说明搭配效果，给出具体穿法，各套侧重不同。不要提季节，禁止虚构材质、版型或额外单品。',
        prompt, Ranking, dict(picks=[dict(index=i, reason="风格一致") for i in range(min(3, len(options)))]))
    picks = result.picks if result else []
    if len(set(p.index for p in picks)) != len(picks) or any(p.index >= len(options) for p in picks):
        source, picks = "fallback", []
    return dict(source=source, picks=[dict(index=p.index, reason=advice_for(p, options[p.index], target))
                                      for p in picks])

