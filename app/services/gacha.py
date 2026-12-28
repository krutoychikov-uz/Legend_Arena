import random
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Hero, Player, PlayerCard
from app.services.missions import increment_mission
from app.services.progression import apply_xp_and_level_up

CAPSULE_CONFIG = {
    "standard": {
        "cost": 100,
        "weights": {1: 45, 2: 30, 3: 17, 4: 6, 5: 2},
    },
    "elite": {
        "cost": 250,
        "weights": {1: 0, 2: 35, 3: 40, 4: 18, 5: 7},
    },
}

MAX_CARD_LEVEL = 10


async def open_capsule(
    db: AsyncSession,
    player: Player,
    capsule_type: str,
    world_id: str = "origin",
) -> dict:
    cfg = CAPSULE_CONFIG[capsule_type]
    cost = cfg["cost"]

    if player.coins < cost:
        raise ValueError("Kapsulani ochish uchun tanga yetarli emas.")

    from app.routers.arena import world_state

    world = next((w for w in await world_state(db, player.id) if w["id"] == world_id), None)
    if not world or not world["unlocked"]:
        raise ValueError("Bu olam hali qulflangan.")

    player.coins -= cost

    rarities = list(cfg["weights"].keys())
    weights = list(cfg["weights"].values())
    rolled_rarity = random.choices(rarities, weights=weights, k=1)[0]

    heroes_res = await db.execute(select(Hero).where(Hero.rarity == rolled_rarity, Hero.code.in_(world["heroes"])))
    candidates = heroes_res.scalars().all()
    if not candidates:
        all_res = await db.execute(select(Hero).where(Hero.code.in_(world["heroes"])))
        candidates = all_res.scalars().all()

    chosen_hero = random.choice(candidates)

    card_res = await db.execute(
        select(PlayerCard).where(
            PlayerCard.player_id == player.id,
            PlayerCard.hero_id == chosen_hero.id,
        )
    )
    player_card = card_res.scalar_one_or_none()

    is_duplicate = player_card is not None
    bonus_coins = 0
    bonus_xp = 15

    if is_duplicate:
        player_card.copies += 1
        if player_card.card_level < MAX_CARD_LEVEL:
            player_card.card_level += 1
        bonus_coins = 20 * chosen_hero.rarity
        bonus_xp = 25
        player.coins += bonus_coins
    else:
        player_card = PlayerCard(
            player_id=player.id,
            hero_id=chosen_hero.id,
            copies=1,
            card_level=1,
        )
        db.add(player_card)
        await db.flush()

    leveled_up, _ = apply_xp_and_level_up(player, bonus_xp)
    await increment_mission(db, player.id, "daily_summon_1", 1)
    await db.commit()
    await db.refresh(player)
    await db.refresh(player_card)

    return {
        "capsule_type": capsule_type,
        "cost": cost,
        "is_duplicate": is_duplicate,
        "bonus_coins": bonus_coins,
        "bonus_xp": bonus_xp,
        "leveled_up": leveled_up,
        "player_card": player_card,
        "hero": chosen_hero,
    }
