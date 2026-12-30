"""Telegram Stars do'koni: paketlar va to'lovni hisobga olish."""
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.database import AsyncSessionLocal
from app.models import Player, StarPayment

# id: (yulduz, tanga)
PACKS = {"small": (25, 500), "medium": (50, 1200), "large": (100, 3000)}
SUPPORT = "@Usm0n0v_A"


def parse_payload(payload: str) -> tuple[str, int] | None:
    pack, _, player_id = payload.partition(":")
    if pack not in PACKS or not player_id.isdigit():
        return None
    return pack, int(player_id)


async def credit(charge_id: str, pack: str, player_id: int) -> bool:
    """Bitta to'lov faqat bir marta hisoblanadi (charge_id takrorlanmaydi)."""
    stars, coins = PACKS[pack]
    async with AsyncSessionLocal() as db:
        db.add(StarPayment(charge_id=charge_id, player_id=player_id, stars=stars, coins=coins))
        try:
            await db.flush()
        except IntegrityError:
            return False
        res = await db.execute(update(Player).where(Player.id == player_id)
                               .values(coins=Player.coins + coins))
        if res.rowcount != 1:
            raise RuntimeError("Player topilmadi")
        await db.commit()
    return True
