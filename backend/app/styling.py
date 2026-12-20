import base64
from io import BytesIO
from typing import Literal

from fastapi import APIRouter, HTTPException
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from app.ai_provider import ask, mode
from app.images import decode_image
from app.wardrobe import Owner

router = APIRouter(prefix="/api/v1/ai", tags=["styling"])
Category = Literal["上衣", "下装", "外套", "鞋子", "连衣裙", "配饰"]
Color = Literal["绿", "白", "蓝", "红", "灰", "棕", "黑"]
Season = Literal["春", "夏", "秋", "冬", "四季"]
Style = Literal["休闲", "通勤", "运动", "简约", "复古", "甜美", "正式"]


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
    image = sanitized_image(body.image)
    source, tags = await ask(
        user.id, "识别单件服饰。多件返回status=multiple，非服饰返回unknown。"
        "单件返回status=ok，name简短中文名，category上衣/下装/外套/鞋子/连衣裙/配饰，"
        "color绿/白/蓝/红/灰/棕/黑，seasons数组春/夏/秋/冬或四季，"
        "style休闲/通勤/运动/简约/复古/甜美/正式。不确定的字段省略。",
        "识别这张图", Tags, dict(status="ok", category="外套", name="示例绿色外套",
                                color="绿", seasons=["春", "秋"], style="休闲"), image)
    return dict(source=source, tags=tags)

