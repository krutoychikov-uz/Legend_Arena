from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import BattleLog, Player, PlayerCard, TeamSlot
from app.routers.arena import wins_today, world_state
from app.services.battle import PAID_WINS_PER_DAY, TRAINING_TIERS
from app.services.boss import BOSSES, BossFight
from app.services.live_battle import Fight
from app.services.missions import increment_mission
from app.services.progression import apply_xp_and_level_up

router = APIRouter(prefix="/api/arena/live", tags=["live"])
FIGHTS: dict[int, Fight] = {}  # server qayta ishga tushsa, boshlangan janglar o'chadi


class StartIn(BaseModel):
    tier_code: str


async def boss_wins(db: AsyncSession, player_id: int) -> tuple[set[str], set[str]]:
    """(yengilgan bosslar, bugun yengilganlari)"""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    base = select(BattleLog.opponent_code).where(
        BattleLog.player_id == player_id, BattleLog.won.is_(True),
        BattleLog.opponent_code.in_(list(BOSSES)))
    ever = set((await db.execute(base)).scalars().all())
    now = set((await db.execute(base.where(BattleLog.created_at >= today))).scalars().all())
    return ever, now


async def open_bosses(db: AsyncSession, player_id: int, beaten: set[str]) -> set[str]:
    """Boss o'z olami ochilganda ochiladi; avval yengilganlari ochiq qoladi."""
    worlds = await world_state(db, player_id)
    return {f"boss_{w['id']}" for w in worlds if w["unlocked"]} | beaten


@router.get("/bosses")
async def bosses(auth=Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    ever, today = await boss_wins(db, auth[0].id)
    opened = await open_bosses(db, auth[0].id, ever)
    return [{"code": code, "name": b["name"], "world": b["world"], "element": b["element"],
             "unlocked": code in opened, "beaten": code in ever, "done_today": code in today,
             "reward": b["daily_coins"] if code in ever else b["first_coins"]}
            for code, b in BOSSES.items()]


class ActIn(BaseModel):
    action: Literal["attack", "ability", "guard"]
    target: str | None = None


@router.post("")
async def start(payload: StartIn, auth=Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    player: Player = auth[0]
    is_boss = payload.tier_code in BOSSES
    if is_boss:
        ever, _ = await boss_wins(db, player.id)
        if payload.tier_code not in await open_bosses(db, player.id, ever):
            raise HTTPException(400, "Avval bu boss olamini oching.")
    elif payload.tier_code not in TRAINING_TIERS:
        raise HTTPException(400, "Bunday jang yo‘q.")
    res = await db.execute(
        select(TeamSlot).where(TeamSlot.player_id == player.id)
        .options(selectinload(TeamSlot.player_card).selectinload(PlayerCard.hero))
        .order_by(TeamSlot.slot_index))
    team = [(s.slot_index, s.player_card, s.player_card.hero) for s in res.scalars().all()]
    if not team:
        raise HTTPException(400, "Avval jamoaga kamida 1 qahramon qo‘shing.")
    fight = FIGHTS[player.id] = (BossFight(team, payload.tier_code) if is_boss
                                 else Fight(team, payload.tier_code, player.level))
    return fight.view()


@router.post("/act")
async def act(payload: ActIn, auth=Depends(get_current_player), db: AsyncSession = Depends(get_db)):
    player: Player = auth[0]
    fight = FIGHTS.get(player.id)
    if not fight:
        raise HTTPException(400, "Jang topilmadi. Qaytadan boshlang.")
    if not fight.done:
        try:
            fight.act(payload.action, payload.target)
        except ValueError as e:
            raise HTTPException(400, str(e))
    view = fight.view()
    if not fight.done or FIGHTS.pop(player.id, None) is None:
        return view

    await db.refresh(player, with_for_update=True)
    coins, xp = 5, 10
    if fight.won and fight.tier_code in BOSSES:
        boss = BOSSES[fight.tier_code]
        ever, today = await boss_wins(db, player.id)
        if fight.tier_code not in ever:
            coins, xp = boss["first_coins"], boss["first_coins"] // 2
        elif fight.tier_code not in today:
            coins, xp = boss["daily_coins"], boss["daily_coins"]
    elif fight.won and await wins_today(db, player.id) < PAID_WINS_PER_DAY:
        tier = TRAINING_TIERS[fight.tier_code]
        coins, xp = tier["reward_coins"], tier["reward_xp"]
    player.battles_played += 1
    if fight.won:
        player.wins += 1
        await increment_mission(db, player.id, "daily_win_1", 1)
    await increment_mission(db, player.id, "daily_battle_3", 1)
    player.coins += coins
    apply_xp_and_level_up(player, xp)
    db.add(BattleLog(player_id=player.id, opponent_code=fight.tier_code, opponent_name=fight.tier_name,
                     won=fight.won, rounds=fight.rounds, xp_earned=xp, coins_earned=coins))
    await db.commit()
    return {**view, "coins": coins, "xp": xp}
