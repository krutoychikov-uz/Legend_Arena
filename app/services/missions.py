from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import MissionProgress

DAILY_MISSIONS: dict[str, dict] = {
    "daily_win_1": {
        "title": "First Strike",
        "description": "Win 1 Automated Arena Battle today.",
        "target": 1,
        "reward_coins": 120,
        "reward_xp": 50,
    },
    "daily_summon_1": {
        "title": "Aether Summoner",
        "description": "Open 1 Hero Capsule today.",
        "target": 1,
        "reward_coins": 100,
        "reward_xp": 40,
    },
    "daily_battle_3": {
        "title": "Arena Grinder",
        "description": "Complete 3 Arena Battles today.",
        "target": 3,
        "reward_coins": 200,
        "reward_xp": 80,
    },
}


def today_utc_str() -> str:
    return datetime.now(timezone.utc).date().isoformat()


async def ensure_daily_missions(db: AsyncSession, player_id: int) -> list[MissionProgress]:
    day = today_utc_str()
    result = await db.execute(
        select(MissionProgress).where(
            MissionProgress.player_id == player_id,
            MissionProgress.mission_date == day,
        )
    )
    existing = {m.mission_code: m for m in result.scalars().all()}

    created = False
    for code, cfg in DAILY_MISSIONS.items():
        if code not in existing:
            row = MissionProgress(
                player_id=player_id,
                mission_code=code,
                mission_date=day,
                progress=0,
                target=cfg["target"],
                claimed=False,
            )
            db.add(row)
            existing[code] = row
            created = True

    if created:
        await db.flush()

    return [existing[c] for c in DAILY_MISSIONS.keys()]


async def increment_mission(db: AsyncSession, player_id: int, mission_code: str, amount: int = 1) -> None:
    day = today_utc_str()
    await ensure_daily_missions(db, player_id)
    result = await db.execute(
        select(MissionProgress).where(
            MissionProgress.player_id == player_id,
            MissionProgress.mission_code == mission_code,
            MissionProgress.mission_date == day,
        )
    )
    mission = result.scalar_one_or_none()
    if mission and not mission.claimed:
        mission.progress = min(mission.target, mission.progress + amount)
