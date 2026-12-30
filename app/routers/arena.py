from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import BattleLog, Player, PlayerCard, TeamSlot
from app.schemas import BattleResultOut, BattleStartIn, TrainingTierOut
from app.services.battle import PAID_WINS_PER_DAY, TRAINING_TIERS, enemy_multiplier, simulate_battle
from app.services.missions import increment_mission
from app.services.progression import apply_xp_and_level_up, xp_required_for_level

router = APIRouter(prefix="/api/arena", tags=["arena"])


async def wins_today(db: AsyncSession, player_id: int) -> int:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    res = await db.execute(
        select(func.count(BattleLog.id)).where(
            BattleLog.player_id == player_id,
            BattleLog.opponent_code.in_(list(TRAINING_TIERS)),
            BattleLog.won.is_(True),
            BattleLog.created_at >= start,
        )
    )
    return res.scalar_one()


@router.get("/tiers", response_model=list[TrainingTierOut])
async def get_training_tiers(
    _auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = _auth_ctx
    used = min(await wins_today(db, player.id), PAID_WINS_PER_DAY)
    return [
        TrainingTierOut(**{**tier, "subtitle": f"{tier['subtitle']} • Bugun: {used}/{PAID_WINS_PER_DAY}",
                           "recommended_power": round(
            tier["recommended_power"] * enemy_multiplier(code, player.level))})
        for code, tier in TRAINING_TIERS.items()
    ]


# eski avtomatik jang manzili yopildi (skript bilan farm qilish mumkin edi)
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

    # parallel so'rovlar limitni aylanib o'tmasin
    await db.refresh(player, with_for_update=True)
    if sim["won"] and await wins_today(db, player.id) >= PAID_WINS_PER_DAY:
        sim["coins_earned"], sim["xp_earned"] = 5, 10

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


REWARDS = {"origin": 500, "shadow": 300, "ice": 700, "fire": 900, "sky": 1200, "forest": 1500}


# Soyalar vodiysi 5 tadan 10 taga ko'paydi: avval 5/5 yig'ganlar huquqini saqlaydi
SHADOW_OLD = ["pulse_scout", "gale_archer", "shadow_weaver", "titan_vanguard", "void_sovereign"]
SHADOW_CUTOFF = datetime(2027, 1, 2, tzinfo=timezone.utc)


async def world_state(db: AsyncSession, player_id: int) -> list[dict]:
    from app.models import Hero, WorldReward
    from app.worlds import WORLDS

    res = await db.execute(
        select(Hero.code)
        .join(PlayerCard, PlayerCard.hero_id == Hero.id)
        .where(PlayerCard.player_id == player_id)
    )
    owned = set(res.scalars().all())
    res = await db.execute(
        select(func.count(PlayerCard.id))
        .join(Hero, PlayerCard.hero_id == Hero.id)
        .where(PlayerCard.player_id == player_id, Hero.code.in_(SHADOW_OLD),
               PlayerCard.acquired_at < SHADOW_CUTOFF)
    )
    old_shadow = res.scalar_one() == len(SHADOW_OLD)
    res = await db.execute(select(WorldReward.world_id).where(WorldReward.player_id == player_id))
    claimed = set(res.scalars().all())
    legacy = old_shadow or "shadow" in claimed or any(c in owned for c in WORLDS[2]["heroes"])
    return [
        {**w, "total": len(w["heroes"]), "owned": [c for c in w["heroes"] if c in owned],
         "reward": REWARDS[w["id"]], "claimed": w["id"] in claimed,
         "legacy": w["id"] == "shadow" and legacy,
         "unlocked": i == 0 or (w["id"] == "ice" and legacy)
         or all(c in owned for c in WORLDS[i - 1]["heroes"])}
        for i, w in enumerate(WORLDS)
    ]


@router.get("/worlds")
async def get_world_progress(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    return await world_state(db, auth_ctx[0].id)


@router.post("/worlds/{world_id}/claim")
async def claim_world_reward(
    world_id: str,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy.exc import IntegrityError
    from app.models import WorldReward

    player, _ = auth_ctx
    world = next((w for w in await world_state(db, player.id) if w["id"] == world_id), None)
    if not world or (len(world["owned"]) < world["total"] and not world["legacy"]):
        raise HTTPException(status_code=400, detail="Olam hali to‘liq yig‘ilmagan.")
    if world["claimed"]:
        raise HTTPException(status_code=400, detail="Mukofot allaqachon olingan.")
    db.add(WorldReward(player_id=player.id, world_id=world_id))
    player.coins += world["reward"]
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Mukofot allaqachon olingan.")
    return {"reward": world["reward"]}
