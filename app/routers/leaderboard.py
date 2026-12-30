from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_player
from app.database import get_db
from app.models import BattleLog, Player, PlayerCustom, WeeklyReward

router = APIRouter(prefix="/api", tags=["leaderboard"])

TASHKENT = timezone(timedelta(hours=5))
# (nomi, belgi, liga kengligi (ball), hafta mukofoti) — pastdan yuqoriga
TIERS = [
    ("Bronza", "🥉", 1000, 80),
    ("Kumush", "🥈", 5000, 200),
    ("Oltin", "🥇", 15000, 400),
    ("Olmos", "💎", 30000, 800),
    ("Afsona", "👑", 50000, 1500),
]


def build_leagues():
    """Har ligani 5 bo'limga ajratadi: 5 (eng past) dan 1 (eng yuqori) gacha."""
    leagues, start = [], 0
    for name, icon, size, reward in TIERS:
        for i in range(5):
            leagues.append((max(1, start + i * size // 5), f"{name} {5 - i}", icon, reward))
        start += size
    return leagues[::-1]


# (kerakli ball, nomi, belgi, hafta mukofoti) — yuqoridan pastga
LEAGUES = build_leagues()


def week_start() -> datetime:
    """Joriy haftaning dushanbasi 00:00 (Toshkent), UTC ko'rinishida."""
    now = datetime.now(TASHKENT)
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return monday.astimezone(timezone.utc)


def league_of(points: int):
    return next((lg for lg in LEAGUES if points >= lg[0]), None)


async def weekly_points(db: AsyncSession, start: datetime, end: datetime) -> list[tuple[int, int]]:
    # har bir g'alaba hisoblanadi; limitdan keyingisi 10 ball (xp) beradi
    total = func.sum(BattleLog.xp_earned)
    res = await db.execute(
        select(BattleLog.player_id, total)
        .where(BattleLog.won.is_(True),
               BattleLog.created_at >= start, BattleLog.created_at < end)
        .group_by(BattleLog.player_id)
        .order_by(total.desc(), func.max(BattleLog.created_at))
    )
    return [(pid, int(points)) for pid, points in res.all()]


async def total_points(db: AsyncSession, before: datetime) -> dict[int, int]:
    """Liga uchun umumiy ball: hech qachon nolga tushmaydi."""
    res = await db.execute(
        select(BattleLog.player_id, func.sum(BattleLog.xp_earned))
        .where(BattleLog.won.is_(True), BattleLog.created_at < before)
        .group_by(BattleLog.player_id))
    return {pid: int(points) for pid, points in res.all()}


async def last_week(db: AsyncSession, player_id: int):
    start = week_start()
    prev = start - timedelta(days=7)
    # mukofot faqat o'tgan hafta yutganlarga, hafta oxiridagi ligaga qarab
    played = player_id in dict(await weekly_points(db, prev, start))
    league = league_of((await total_points(db, start)).get(player_id, 0)) if played else None
    return prev.astimezone(TASHKENT).date().isoformat(), league


@router.get("/leaderboard")
async def get_leaderboard(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    start = week_start()
    end = start + timedelta(days=7)
    ranking = await weekly_points(db, start, end)

    totals = await total_points(db, end)
    top = ranking[:50]
    res = await db.execute(select(Player).where(Player.id.in_([pid for pid, _ in top])))
    players = {p.id: p for p in res.scalars().all()}
    res = await db.execute(select(PlayerCustom.player_id, PlayerCustom.avatar)
                           .where(PlayerCustom.player_id.in_([pid for pid, _ in top])))
    avatars = dict(res.all())
    entries = []
    for rank, (pid, points) in enumerate(top, start=1):
        lg = league_of(totals[pid])
        entries.append({"rank": rank, "name": players[pid].display_name, "points": points, "total": totals[pid],
                        "league": lg[1], "icon": lg[2], "is_me": pid == player.id,
                        "avatar": avatars.get(pid)})

    my_points = dict(ranking).get(player.id, 0)
    my_total = totals.get(player.id, 0)
    mine = league_of(my_total)
    upcoming = next((lg for lg in reversed(LEAGUES) if lg[0] > my_total), None)

    week, prev_league = await last_week(db, player.id)
    claimed = await db.scalar(select(WeeklyReward.id).where(
        WeeklyReward.player_id == player.id, WeeklyReward.week == week))

    return {
        "entries": entries,
        "my_rank": next((i for i, (pid, _) in enumerate(ranking, 1) if pid == player.id), None),
        "my_points": my_points,
        "total_points": my_total,
        "progress": (100 if not upcoming else
                     int(100 * (my_total - (mine[0] if mine else 0)) / (upcoming[0] - (mine[0] if mine else 0)))),
        "league": f"{mine[2]} {mine[1]}" if mine else "Ligasiz",
        "next": {"name": upcoming[1], "need": upcoming[0] - my_total} if upcoming else None,
        "seconds_left": int((end - datetime.now(timezone.utc)).total_seconds()),
        "reward": {"league": prev_league[1], "coins": prev_league[3]} if prev_league and not claimed else None,
    }


@router.post("/leaderboard/claim")
async def claim_weekly_reward(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    week, lg = await last_week(db, player.id)
    if not lg:
        raise HTTPException(status_code=400, detail="O‘tgan hafta uchun mukofot yo‘q.")
    await db.refresh(player, with_for_update=True)
    db.add(WeeklyReward(player_id=player.id, week=week))
    player.coins += lg[3]
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Mukofot allaqachon olingan.")
    return {"reward": lg[3]}
