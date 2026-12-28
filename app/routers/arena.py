from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import BattleLog, Player, PlayerCard, TeamSlot
from app.schemas import BattleResultOut, BattleStartIn, TrainingTierOut
from app.services.battle import TRAINING_TIERS, enemy_multiplier, simulate_battle
from app.services.missions import increment_mission
from app.services.progression import apply_xp_and_level_up, xp_required_for_level

router = APIRouter(prefix="/api/arena", tags=["arena"])


@router.get("/tiers", response_model=list[TrainingTierOut])
async def get_training_tiers(
    _auth_ctx: tuple[Player, bool] = Depends(get_current_player),
):
    player, _ = _auth_ctx
    return [
        TrainingTierOut(**{**tier, "recommended_power": round(
            tier["recommended_power"] * enemy_multiplier(code, player.level))})
        for code, tier in TRAINING_TIERS.items()
    ]


@router.post("/battle", response_model=BattleResultOut)
async def start_training_battle(
    payload: BattleStartIn,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx

    slots_res = await db.execute(
        select(TeamSlot)
        .where(TeamSlot.player_id == player.id)
        .options(selectinload(TeamSlot.player_card).selectinload(PlayerCard.hero))
        .order_by(TeamSlot.slot_index)
    )
    slots = slots_res.scalars().all()

    if not slots:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Avval jamoaga kamida 1 qahramon qo‘shing.",
        )

    team_tuples = [(s.slot_index, s.player_card, s.player_card.hero) for s in slots]
    sim = simulate_battle(team_tuples, payload.tier_code, player.level)

    player.battles_played += 1
    if sim["won"]:
        player.wins += 1
        await increment_mission(db, player.id, "daily_win_1", 1)

    await increment_mission(db, player.id, "daily_battle_3", 1)
    player.coins += sim["coins_earned"]
    leveled_up, _ = apply_xp_and_level_up(player, sim["xp_earned"])

    log = BattleLog(
        player_id=player.id,
        opponent_code=payload.tier_code,
        opponent_name=sim["tier_name"],
        won=sim["won"],
        rounds=sim["rounds"],
        xp_earned=sim["xp_earned"],
        coins_earned=sim["coins_earned"],
    )
    db.add(log)
    await db.commit()
    await db.refresh(player)

    return BattleResultOut(
        won=sim["won"],
        tier_name=sim["tier_name"],
        rounds=sim["rounds"],
        xp_earned=sim["xp_earned"],
        coins_earned=sim["coins_earned"],
        leveled_up=leveled_up,
        new_level=player.level,
        new_xp=player.xp,
        xp_to_next=xp_required_for_level(player.level),
        new_coins=player.coins,
        player_units=sim["player_units"],
        enemy_units=sim["enemy_units"],
        events=sim["events"],
    )


@router.get("/worlds")
async def get_world_progress(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    from app.models import Hero
    from app.worlds import WORLDS

    player, _ = auth_ctx
    res = await db.execute(
        select(Hero.code)
        .join(PlayerCard, PlayerCard.hero_id == Hero.id)
        .where(PlayerCard.player_id == player.id)
    )
    owned = set(res.scalars().all())
    return [
        {**w, "total": len(w["heroes"]), "owned": [c for c in w["heroes"] if c in owned]}
        for w in WORLDS
    ]
