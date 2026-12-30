from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_player
from app.database import get_db
from app.models import Player, TeamSlot
from app.routers.profile import serialize_card
from app.schemas import CapsuleOpenIn, CapsuleOpenOut, CapsuleResultOut
from app.services.gacha import free_status, open_capsule, refill_free
from app.services.progression import xp_required_for_level

router = APIRouter(prefix="/api/gacha", tags=["gacha"])


@router.get("/free")
async def get_free_capsule(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    await db.refresh(player, with_for_update=True)
    free = await refill_free(db, player.id)
    await db.commit()
    return free_status(free)


@router.post("/open", response_model=CapsuleOpenOut)
async def open_hero_capsule(
    payload: CapsuleOpenIn,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx

    try:
        outcome = await open_capsule(db, player, payload.capsule_type, payload.world_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    slot_res = await db.execute(select(TeamSlot).where(TeamSlot.player_id == player.id))
    slots = {s.player_card_id: s.slot_index for s in slot_res.scalars().all()}

    results = []
    for item in outcome["results"]:
        card = item["player_card"]
        card.hero = item["hero"]
        results.append(
            CapsuleResultOut(
                is_duplicate=item["is_duplicate"],
                bonus_coins=item["bonus_coins"],
                card=serialize_card(card, slot_index=slots.get(card.id)),
            )
        )

    return CapsuleOpenOut(
        capsule_type=outcome["capsule_type"],
        cost=outcome["cost"],
        is_duplicate=results[0].is_duplicate,
        bonus_coins=outcome["bonus_coins"],
        bonus_xp=outcome["bonus_xp"],
        coins_remaining=player.coins,
        level=player.level,
        xp=player.xp,
        xp_to_next=xp_required_for_level(player.level),
        leveled_up=outcome["leveled_up"],
        card=results[0].card,
        results=results,
    )
