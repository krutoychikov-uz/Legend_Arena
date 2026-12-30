from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_player
from app.database import get_db
from app.models import MissionProgress, Player
from app.schemas import MissionClaimOut, MissionOut
from app.services.missions import DAILY_MISSIONS, ensure_daily_missions, today_utc_str
from app.services.progression import apply_xp_and_level_up, xp_required_for_level

router = APIRouter(prefix="/api/missions", tags=["missions"])


@router.get("", response_model=list[MissionOut])
async def list_daily_missions(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    rows = await ensure_daily_missions(db, player.id)
    await db.commit()

    out: list[MissionOut] = []
    for row in rows:
        cfg = DAILY_MISSIONS[row.mission_code]
        out.append(
            MissionOut(
                code=row.mission_code,
                title=cfg["title"],
                description=cfg["description"],
                progress=row.progress,
                target=row.target,
                reward_coins=cfg["reward_coins"],
                reward_xp=cfg["reward_xp"],
                completed=row.progress >= row.target,
                claimed=row.claimed,
            )
        )
    return out


@router.post("/{mission_code}/claim", response_model=MissionClaimOut)
async def claim_mission_reward(
    mission_code: str,
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    if mission_code not in DAILY_MISSIONS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Noma’lum topshiriq.")

    day = today_utc_str()
    await ensure_daily_missions(db, player.id)
    await db.refresh(player, with_for_update=True)
    res = await db.execute(
        select(MissionProgress).where(
            MissionProgress.player_id == player.id,
            MissionProgress.mission_code == mission_code,
            MissionProgress.mission_date == day,
        )
    )
    mission = res.scalar_one_or_none()

    if mission is None or mission.progress < mission.target:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Topshiriq hali bajarilmagan.",
        )

    if mission.claimed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mukofot bugun olingan.",
        )

    cfg = DAILY_MISSIONS[mission_code]
    mission.claimed = True
    player.coins += cfg["reward_coins"]
    leveled_up, _ = apply_xp_and_level_up(player, cfg["reward_xp"])

    await db.commit()
    await db.refresh(player)

    return MissionClaimOut(
        code=mission_code,
        reward_coins=cfg["reward_coins"],
        reward_xp=cfg["reward_xp"],
        coins=player.coins,
        level=player.level,
        xp=player.xp,
        xp_to_next=xp_required_for_level(player.level),
        leveled_up=leveled_up,
    )
