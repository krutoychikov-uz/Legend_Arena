from urllib.parse import quote

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Player, Referral

BOT_USERNAME = "Legendarena_gamebot"
INVITER_COINS, INVITEE_COINS = 300, 150


def invite_link(telegram_id: int) -> str:
    return f"https://t.me/{BOT_USERNAME}?start=ref_{telegram_id}"


def share_url(telegram_id: int) -> str:
    text = "LEGEND ARENA o‘yiniga qo‘shiling va sovg‘a tanga oling!"
    return f"https://t.me/share/url?url={quote(invite_link(telegram_id), safe='')}&text={quote(text)}"


async def remember_invite(db: AsyncSession, invitee_id: int, payload: str | None) -> None:
    """/start ref_<id> kelganda chaqiriladi. Mukofot o'yin ochilganda beriladi."""
    if not payload or not payload.startswith("ref_") or not payload[4:].isdecimal():
        return
    inviter_id = int(payload[4:])
    if inviter_id == invitee_id or inviter_id >= 2**63:
        return
    ids = (await db.execute(
        select(Player.telegram_id).where(Player.telegram_id.in_([inviter_id, invitee_id]))
    )).scalars().all()
    # taklif qilgan o'yinchi bo'lishi, taklif qilingan esa yangi bo'lishi kerak
    if inviter_id not in ids or invitee_id in ids:
        return
    if await db.get(Referral, invitee_id) is None:
        db.add(Referral(invitee_telegram_id=invitee_id, inviter_telegram_id=inviter_id, rewarded=0))
        await db.commit()


async def reward_referral(db: AsyncSession, player: Player) -> None:
    """Yangi o'yinchi yaratilayotganda (commitdan oldin) chaqiriladi."""
    ref = await db.get(Referral, player.telegram_id)
    if ref is None or ref.rewarded:
        return
    await db.execute(
        update(Player)
        .where(Player.telegram_id == ref.inviter_telegram_id)
        .values(coins=Player.coins + INVITER_COINS)
    )
    player.coins += INVITEE_COINS
    ref.rewarded = 1


async def referral_count(db: AsyncSession, telegram_id: int) -> int:
    res = await db.execute(
        select(func.count()).select_from(Referral).where(
            Referral.inviter_telegram_id == telegram_id, Referral.rewarded == 1
        )
    )
    return res.scalar_one()
