from aiogram import Bot
from aiogram.types import LabeledPrice
from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_player
from app.config import get_settings
from app.services.gacha import PITY_MAX, PITY_MIN, STANDARD_WEIGHTS
from app.services.shop import PACKS

router = APIRouter(prefix="/api/shop", tags=["shop"])


@router.get("")
async def catalog(_auth=Depends(get_current_player)):
    total = sum(STANDARD_WEIGHTS.values())
    return {
        "packs": [{"id": k, "stars": s, "coins": c} for k, (s, c) in PACKS.items()],
        "odds": {str(r): round(100 * w / total, 1) for r, w in STANDARD_WEIGHTS.items()},
        "pity": [PITY_MIN, PITY_MAX],
    }


@router.post("/invoice/{pack_id}")
async def invoice(pack_id: str, auth=Depends(get_current_player)):
    if pack_id not in PACKS:
        raise HTTPException(404, "Bunday mahsulot yo‘q.")
    stars, coins = PACKS[pack_id]
    async with Bot(token=get_settings().BOT_TOKEN) as bot:
        link = await bot.create_invoice_link(
            title=f"{coins} tanga",
            description=f"LEGEND ARENA: {coins} o‘yin tangasi",
            payload=f"{pack_id}:{auth[0].id}",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label=f"{coins} tanga", amount=stars)],
        )
    return {"link": link}
