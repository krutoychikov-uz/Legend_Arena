from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import Player, PlayerCard, TeamSlot
from app.schemas import LeaderboardEntryOut, LeaderboardOut
from app.services.progression import compute_card_stats

router = APIRouter(prefix="/api", tags=["leaderboard"])


@router.get("/leaderboard", response_model=LeaderboardOut)
async def get_leaderboard(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    current_player, _ = auth_ctx

    res = await db.execute(
        select(Player)
        .options(
            selectinload(Player.team_slots)
            .selectinload(TeamSlot.player_card)
            .selectinload(PlayerCard.hero)
        )
        .order_by(Player.level.desc(), Player.xp.desc(), Player.wins.desc())
        .limit(50)
    )
    players = res.scalars().all()

    entries: list[LeaderboardEntryOut] = []
    my_rank: int | None = None

    for idx, p in enumerate(players, start=1):
        squad_power = 0
        for slot in p.team_slots:
            if slot.player_card and slot.player_card.hero:
                stats = compute_card_stats(slot.player_card.hero, slot.player_card.card_level)
                squad_power += stats["power"]

        is_me = p.id == current_player.id
        if is_me:
            my_rank = idx

        entries.append(
            LeaderboardEntryOut(
                rank=idx,
                player_id=p.id,
                username=p.username,
                display_name=p.display_name,
                level=p.level,
                xp=p.xp,
                wins=p.wins,
                squad_power=squad_power,
                is_me=is_me,
            )
        )

    return LeaderboardOut(entries=entries, my_rank=my_rank)
