from app.models import Hero, Player, PlayerCard


def xp_required_for_level(level: int) -> int:
    return 100 * level


def apply_xp_and_level_up(player: Player, xp_gain: int) -> tuple[bool, int]:
    """Add XP to player, process any level-ups, and award level-up coin bonuses."""
    player.xp += xp_gain
    levels_gained = 0

    while player.xp >= xp_required_for_level(player.level):
        player.xp -= xp_required_for_level(player.level)
        player.level += 1
        levels_gained += 1
        player.coins += 50 * player.level

    return levels_gained > 0, levels_gained


def compute_card_stats(hero: Hero, card_level: int) -> dict[str, int]:
    multiplier = 1.0 + (card_level - 1) * 0.08
    atk = round(hero.base_attack * multiplier)
    defn = round(hero.base_defense * multiplier)
    spd = round(hero.base_speed * multiplier)
    power = atk * 2 + defn * 2 + spd + hero.rarity * 15
    return {
        "attack": atk,
        "defense": defn,
        "speed": spd,
        "power": power,
    }
