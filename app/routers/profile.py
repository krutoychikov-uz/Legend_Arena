from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_player
from app.database import get_db
from app.models import BattleLog, Hero, Player, PlayerCard, PlayerCustom, TeamSlot
from app.routers.customize import NAME_PRICE
from app.schemas import (
    BattleLogSummaryOut,
    HeroOut,
    PlayerCardOut,
    PlayerProfileOut,
    TeamSlotOut,
)
from app.services.referral import (
    INVITEE_COINS,
    INVITER_COINS,
    referral_count,
    share_url,
)
from app.services.progression import compute_card_stats, xp_required_for_level

router = APIRouter(prefix="/api", tags=["profile"])


def serialize_card(card: PlayerCard, slot_index: int | None = None) -> PlayerCardOut:
    hero = card.hero
    stats = compute_card_stats(hero, card.card_level)
    return PlayerCardOut(
        card_id=card.id,
        copies=card.copies,
        card_level=card.card_level,
        attack=stats["attack"],
        defense=stats["defense"],
        speed=stats["speed"],
        power=stats["power"],
        slot_index=slot_index,
        hero=HeroOut(
            id=hero.id,
            code=hero.code,
            name=hero.name,
            title=hero.title,
            element=hero.element,
            role=hero.role,
            rarity=hero.rarity,
            base_attack=hero.base_attack,
            base_defense=hero.base_defense,
            base_speed=hero.base_speed,
            ability_name=hero.ability_name,
            ability_desc=hero.ability_desc,
            accent_color=hero.accent_color,
            lore=hero.lore,
        ),
    )


@router.get("/referral")
async def get_referral(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, _ = auth_ctx
    return {
        "share_url": share_url(player.telegram_id),
        "count": await referral_count(db, player.telegram_id),
        "inviter_coins": INVITER_COINS,
        "invitee_coins": INVITEE_COINS,
    }


@router.get("/profile", response_model=PlayerProfileOut)
async def get_profile(
    auth_ctx: tuple[Player, bool] = Depends(get_current_player),
    db: AsyncSession = Depends(get_db),
):
    player, dev_mode = auth_ctx

    total_heroes = (await db.execute(select(func.count(Hero.id)))).scalar_one()
    owned_heroes = (
        await db.execute(
            select(func.count(PlayerCard.id)).where(PlayerCard.player_id == player.id)
        )
    ).scalar_one()

    slots_res = await db.execute(
        select(TeamSlot)
        .where(TeamSlot.player_id == player.id)
        .options(selectinload(TeamSlot.player_card).selectinload(PlayerCard.hero))
        .order_by(TeamSlot.slot_index)
    )
    slots = slots_res.scalars().all()

    team_out: list[TeamSlotOut] = []
    squad_power = 0
    for s in slots:
        card_out = serialize_card(s.player_card, slot_index=s.slot_index)
        squad_power += card_out.power
        team_out.append(TeamSlotOut(slot_index=s.slot_index, card=card_out))

    logs_res = await db.execute(
        select(BattleLog)
        .where(BattleLog.player_id == player.id)
        .order_by(BattleLog.created_at.desc())
        .limit(5)
    )
    recent_battles = [
        BattleLogSummaryOut(
            id=b.id,
            opponent_name=b.opponent_name,
            won=b.won,
            rounds=b.rounds,
            xp_earned=b.xp_earned,
            coins_earned=b.coins_earned,
            created_at=b.created_at,
        )
        for b in logs_res.scalars().all()
    ]

    custom = await db.get(PlayerCustom, player.id)

    return PlayerProfileOut(
        id=player.id,
        telegram_id=player.telegram_id,
        username=player.username,
        display_name=player.display_name,
        avatar=custom.avatar if custom else None,
        name_price=NAME_PRICE if custom and custom.name_changes else 0,
        level=player.level,
        xp=player.xp,
        xp_to_next=xp_required_for_level(player.level),
        coins=player.coins,
        wins=player.wins,
        battles_played=player.battles_played,
        owned_heroes_count=owned_heroes,
        total_heroes_count=total_heroes,
        squad_power=squad_power,
        team=team_out,
        recent_battles=recent_battles,
        dev_mode=dev_mode,
    )
