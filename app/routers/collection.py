from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import Player, PlayerCard, TeamSlot
from app.routers.profile import serialize_card
from app.services.gacha import MAX_CARD_LEVEL
from app.schemas import PlayerCardOut, TeamSlotOut, TeamUpdateIn

router = APIRouter(prefix="/api", tags=["collection"])


@router.get("/collection", response_model=list[PlayerCardOut])
async def get_collection(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx

    slots_res = await db.execute(
        select(TeamSlot).where(TeamSlot.player_id == player.id)
    )
    slot_map = {s.player_card_id: s.slot_index for s in slots_res.scalars().all()}

    cards_res = await db.execute(
        select(PlayerCard)
        .where(PlayerCard.player_id == player.id)
        .options(selectinload(PlayerCard.hero))
    )
    cards = cards_res.scalars().all()

    serialized = [
        serialize_card(c, slot_index=slot_map.get(c.id))
        for c in cards
    ]
    serialized.sort(key=lambda c: (-c.hero.rarity, -c.power, c.hero.name))
    return serialized


@router.put("/team", response_model=list[TeamSlotOut])
async def update_team(
    payload: TeamUpdateIn,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx

    if len(set(payload.card_ids)) != len(payload.card_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Har bir o‘ringa boshqa qahramon qo‘ying.",
        )

    cards_res = await db.execute(
        select(PlayerCard)
        .where(
            PlayerCard.player_id == player.id,
            PlayerCard.id.in_(payload.card_ids),
        )
        .options(selectinload(PlayerCard.hero))
    )
    owned_cards = {c.id: c for c in cards_res.scalars().all()}

    if len(owned_cards) != len(payload.card_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tanlangan kartalardan biri sizniki emas.",
        )

    await db.execute(delete(TeamSlot).where(TeamSlot.player_id == player.id))
    await db.flush()

    out: list[TeamSlotOut] = []
    for idx, cid in enumerate(payload.card_ids, start=1):
        slot = TeamSlot(player_id=player.id, slot_index=idx, player_card_id=cid)
        db.add(slot)
        out.append(TeamSlotOut(slot_index=idx, card=serialize_card(owned_cards[cid], slot_index=idx)))

    await db.commit()
    return out


@router.post("/cards/{card_id}/upgrade")
async def upgrade_card(
    card_id: int,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    await db.refresh(player, with_for_update=True)  # ikki marta bosishdan himoya
    res = await db.execute(
        select(PlayerCard)
        .where(PlayerCard.id == card_id, PlayerCard.player_id == player.id)
        .options(selectinload(PlayerCard.hero))
    )
    card = res.scalar_one_or_none()
    if not card:
        raise HTTPException(status_code=404, detail="Karta topilmadi.")
    if card.card_level >= MAX_CARD_LEVEL:
        raise HTTPException(status_code=400, detail="Karta maksimal darajada.")
    cost = 30 * card.hero.rarity * card.card_level
    if player.coins < cost:
        raise HTTPException(status_code=400, detail=f"Tanga yetarli emas: {cost} kerak.")
    player.coins -= cost
    card.card_level += 1
    await db.commit()
    return {"level": card.card_level, "cost": cost}
