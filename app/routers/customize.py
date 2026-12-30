import base64
import binascii
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_player
from app.database import get_db
from app.models import Player, PlayerCustom

router = APIRouter(prefix="/api/me", tags=["customize"])

NAME_PRICE = 200  # birinchi o'zgartirish bepul
NAME_RE = re.compile(r"[\w \-'‘’ʻ]{3,20}")
AVATAR_PREFIX = "data:image/jpeg;base64,"


class NameIn(BaseModel):
    name: str


class AvatarIn(BaseModel):
    image: str = Field(max_length=80_000)


async def get_custom(db: AsyncSession, player: Player) -> PlayerCustom:
    await db.refresh(player, with_for_update=True)  # parallel so'rovlardan himoya
    custom = await db.get(PlayerCustom, player.id)
    if not custom:
        custom = PlayerCustom(player_id=player.id, name_changes=0)
        db.add(custom)
    return custom


@router.post("/name")
async def set_name(payload: NameIn, auth=Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    player: Player = auth[0]
    name = " ".join(payload.name.split())
    if not NAME_RE.fullmatch(name):
        raise HTTPException(400, "Taxallus 3–20 belgi: harf, raqam, bo‘sh joy, _ yoki -.")
    taken = await db.scalar(select(Player.id).where(
        func.lower(Player.display_name) == name.lower(), Player.id != player.id).limit(1))
    if taken:
        raise HTTPException(400, "Bu taxallus band.")
    custom = await get_custom(db, player)
    if custom.nickname == name:
        raise HTTPException(400, "Bu sizning hozirgi taxallusingiz.")
    price = NAME_PRICE if custom.name_changes else 0
    if player.coins < price:
        raise HTTPException(400, f"Tanga yetarli emas: {price} kerak.")
    player.coins -= price
    player.display_name = custom.nickname = name
    custom.name_changes += 1
    await db.commit()
    return {"ok": True}


@router.post("/avatar")
async def set_avatar(payload: AvatarIn, auth=Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    if not payload.image.startswith(AVATAR_PREFIX):
        raise HTTPException(400, "Rasm formati noto‘g‘ri.")
    try:
        raw = base64.b64decode(payload.image[len(AVATAR_PREFIX):], validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "Rasm buzilgan.")
    if not raw.startswith(b"\xff\xd8\xff"):
        raise HTTPException(400, "Rasm formati noto‘g‘ri.")
    custom = await get_custom(db, auth[0])
    custom.avatar = payload.image
    await db.commit()
    return {"ok": True}
