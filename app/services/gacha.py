import random
import time
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import FreeCapsule, GachaPity, Hero, Player, PlayerCard
from app.services.missions import increment_mission
from app.services.progression import apply_xp_and_level_up

STANDARD_WEIGHTS = {1: 45, 2: 30, 3: 17, 4: 6, 5: 2}

CAPSULE_CONFIG = {
    "free": {"cost": 0, "count": 1},
    "standard": {"cost": 120, "count": 1},
    "ten": {"cost": 1200, "count": 10},
}

# 5★ kafolati: har safar shu oraliqdan yashirin son tanlanadi
PITY_MIN, PITY_MAX = 50, 90

MAX_CARD_LEVEL = 10

# Bepul kapsula: har 2 soatda 1 ta, zaxirada ko'pi bilan 5 ta
FREE_PERIOD, FREE_MAX = 2 * 60 * 60, 5


async def refill_free(db: AsyncSession, player_id: int) -> FreeCapsule:
    now = int(time.time())
    free = await db.get(FreeCapsule, player_id)
    if free is None:
        free = FreeCapsule(player_id=player_id, stock=1, last_refill=now)
        db.add(free)
    gained = (now - free.last_refill) // FREE_PERIOD
    free.stock = min(FREE_MAX, free.stock + gained)
    free.last_refill += gained * FREE_PERIOD
    if free.stock >= FREE_MAX:
        free.last_refill = now
    return free


def free_status(free: FreeCapsule) -> dict:
    next_in = 0
    if free.stock < FREE_MAX:
        next_in = max(0, free.last_refill + FREE_PERIOD - int(time.time()))
    return {"stock": free.stock, "max": FREE_MAX, "next_in": next_in}


async def open_capsule(
    db: AsyncSession,
    player: Player,
    capsule_type: str,
    world_id: str = "origin",
) -> dict:
    cfg = CAPSULE_CONFIG[capsule_type]
    cost, count = cfg["cost"], cfg["count"]

    # ikki marta bosilganda tanga ikki marta to'g'ri hisoblanishi uchun
    await db.refresh(player, with_for_update=True)

    if player.coins < cost:
        raise ValueError("Kapsulani ochish uchun tanga yetarli emas.")

    from app.routers.arena import world_state

    world = next((w for w in await world_state(db, player.id) if w["id"] == world_id), None)
    if not world or not world["unlocked"]:
        raise ValueError("Bu olam hali qulflangan.")

    if capsule_type == "free":
        free = await refill_free(db, player.id)
        if free.stock < 1:
            raise ValueError("Bepul kapsula hali tayyor emas.")
        free.stock -= 1

    player.coins -= cost

    pity = await db.get(GachaPity, player.id)
    if pity is None:
        pity = GachaPity(player_id=player.id, pulls=0, target=random.randint(PITY_MIN, PITY_MAX))
        db.add(pity)

    heroes_res = await db.execute(select(Hero).where(Hero.code.in_(world["heroes"])))
    pool = heroes_res.scalars().all()

    results = []
    total_xp = 0
    total_bonus = 0
    has_four_plus = False

    for i in range(count):
        pity.pulls += 1
        if pity.pulls >= pity.target:
            rarity = 5
        else:
            weights = STANDARD_WEIGHTS
            # 10 talikda oxirgi karta: hali 4★+ chiqmagan bo'lsa kafolat
            if count == 10 and i == 9 and not has_four_plus:
                weights = {4: 6, 5: 2}
            rarity = random.choices(list(weights), weights=list(weights.values()), k=1)[0]

        hero = random.choice([h for h in pool if h.rarity == rarity] or pool)
        has_four_plus = has_four_plus or hero.rarity >= 4
        if hero.rarity == 5:
            pity.pulls = 0
            pity.target = random.randint(PITY_MIN, PITY_MAX)

        card_res = await db.execute(
            select(PlayerCard).where(
                PlayerCard.player_id == player.id,
                PlayerCard.hero_id == hero.id,
            )
        )
        card = card_res.scalar_one_or_none()

        is_duplicate = card is not None
        bonus_coins = 0
        if is_duplicate:
            card.copies += 1
            if card.card_level < MAX_CARD_LEVEL:
                card.card_level += 1
            bonus_coins = 20 * hero.rarity
            total_xp += 25
        else:
            card = PlayerCard(player_id=player.id, hero_id=hero.id, copies=1, card_level=1)
            db.add(card)
            total_xp += 15
        await db.flush()

        total_bonus += bonus_coins
        results.append(
            {"player_card": card, "hero": hero, "is_duplicate": is_duplicate, "bonus_coins": bonus_coins}
        )

    player.coins += total_bonus
    leveled_up, _ = apply_xp_and_level_up(player, total_xp)
    await increment_mission(db, player.id, "daily_summon_1", count)
    await db.commit()
    await db.refresh(player)

    return {
        "capsule_type": capsule_type,
        "cost": cost,
        "bonus_coins": total_bonus,
        "bonus_xp": total_xp,
        "leveled_up": leveled_up,
        "results": results,
    }
