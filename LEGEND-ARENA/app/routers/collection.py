from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import Player, PlayerCard, TeamSlot
from app.routers.profile import serialize_card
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
            detail="Each team slot must contain a distinct hero card.",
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
            detail="One or more selected cards do not belong to your collection.",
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
