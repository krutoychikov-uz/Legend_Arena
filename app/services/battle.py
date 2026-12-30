import random
from dataclasses import dataclass
from app.models import Hero, PlayerCard
from app.services.progression import compute_card_stats

PAID_WINS_PER_DAY = 10  # kuniga to'liq mukofotli g'alabalar

TRAINING_TIERS: dict[str, dict] = {
    "tier_1": {
        "code": "tier_1",
        "name": "Dronlar to‘qnashuvi",
        "subtitle": "Akademiya mashq botlari",
        "recommended_power": 190,
        "reward_coins": 25,
        "reward_xp": 35,
        "enemies": [
            {"name": "Scout Bot A-1", "element": "Volt", "rarity": 1, "attack": 22, "defense": 14, "speed": 26, "ability": "Static Tap"},
            {"name": "Shield Unit B-2", "element": "Geo", "rarity": 1, "attack": 18, "defense": 26, "speed": 18, "ability": "Plate Bash"},
            {"name": "Pulse Drone C-3", "element": "Aero", "rarity": 1, "attack": 24, "defense": 16, "speed": 28, "ability": "Wind Burst"},
        ],
    },
    "tier_2": {
        "code": "tier_2",
        "name": "Kiber nazoratchilar",
        "subtitle": "7-sektor taktik jamoasi",
        "recommended_power": 320,
        "reward_coins": 40,
        "reward_xp": 65,
        "enemies": [
            {"name": "Enforcer Striker", "element": "Pyro", "rarity": 2, "attack": 36, "defense": 22, "speed": 35, "ability": "Flare Kick"},
            {"name": "Aegis Mech MK-II", "element": "Prism", "rarity": 2, "attack": 28, "defense": 40, "speed": 25, "ability": "Hardlight Slam"},
            {"name": "Specter Ranger", "element": "Void", "rarity": 3, "attack": 42, "defense": 24, "speed": 42, "ability": "Shadow Volley"},
        ],
    },
    "tier_3": {
        "code": "tier_3",
        "name": "Oliy sharpalar",
        "subtitle": "Gologramma afsona ustalari",
        "recommended_power": 490,
        "reward_coins": 60,
        "reward_xp": 110,
        "enemies": [
            {"name": "Phantom Raiden", "element": "Volt", "rarity": 4, "attack": 54, "defense": 34, "speed": 52, "ability": "Chrono Cut"},
            {"name": "Phantom Magnus", "element": "Geo", "rarity": 4, "attack": 44, "defense": 56, "speed": 35, "ability": "Gravity Crush"},
            {"name": "Apex Akira", "element": "Solar", "rarity": 5, "attack": 64, "defense": 42, "speed": 56, "ability": "Nova Flare"},
        ],
    },
}


# (boshlang'ich, har darajaga qo'shimcha, maksimum)
TIER_SCALING = {
    "tier_1": (1.10, 0.02, 1.5),
    "tier_2": (1.36, 0.03, 1.9),
    "tier_3": (1.23, 0.04, 2.2),
}


def enemy_multiplier(tier_code: str, player_level: int) -> float:
    base, step, cap = TIER_SCALING[tier_code]
    return min(cap, base + step * (max(1, player_level) - 1))


@dataclass
class CombatUnit:
    uid: str
    side: str  # "player" | "enemy"
    name: str
    element: str
    rarity: int
    atk: int
    defn: int
    spd: int
    max_hp: int
    hp: int
    ability_name: str
    ability_mult: float
    turns_taken: int = 0


def build_player_unit(slot_index: int, card: PlayerCard, hero: Hero) -> CombatUnit:
    stats = compute_card_stats(hero, card.card_level)
    max_hp = 120 + stats["defense"] * 4 + hero.rarity * 18
    ability_mult = 1.3 + hero.rarity * 0.07
    return CombatUnit(
        uid=f"p_{slot_index}",
        side="player",
        name=hero.name,
        element=hero.element,
        rarity=hero.rarity,
        atk=stats["attack"],
        defn=stats["defense"],
        spd=stats["speed"],
        max_hp=max_hp,
        hp=max_hp,
        ability_name=hero.ability_name,
        ability_mult=ability_mult,
    )


def build_enemy_unit(idx: int, spec: dict, mult: float = 1.0) -> CombatUnit:
    atk = round(spec["attack"] * mult)
    defn = round(spec["defense"] * (1 + (mult - 1) * 0.6))
    max_hp = 115 + defn * 4 + spec["rarity"] * 18
    return CombatUnit(
        uid=f"e_{idx}",
        side="enemy",
        name=spec["name"],
        element=spec["element"],
        rarity=spec["rarity"],
        atk=atk,
        defn=defn,
        spd=spec["speed"],
        max_hp=max_hp,
        hp=max_hp,
        ability_name=spec["ability"],
        ability_mult=1.3 + spec["rarity"] * 0.06,
    )


def simulate_battle(
    player_team: list[tuple[int, PlayerCard, Hero]],
    tier_code: str,
    player_level: int = 1,
) -> dict:
    tier = TRAINING_TIERS[tier_code]
    player_units = [build_player_unit(slot, card, hero) for slot, card, hero in player_team]
    enemy_units = [build_enemy_unit(i + 1, spec, enemy_multiplier(tier_code, player_level)) for i, spec in enumerate(tier["enemies"])]

    initial_player_snapshot = [
        {
            "uid": u.uid,
            "name": u.name,
            "element": u.element,
            "rarity": u.rarity,
            "max_hp": u.max_hp,
            "atk": u.atk,
            "defn": u.defn,
            "spd": u.spd,
        }
        for u in player_units
    ]
    initial_enemy_snapshot = [
        {
            "uid": u.uid,
            "name": u.name,
            "element": u.element,
            "rarity": u.rarity,
            "max_hp": u.max_hp,
            "atk": u.atk,
            "defn": u.defn,
            "spd": u.spd,
        }
        for u in enemy_units
    ]

    events: list[dict] = []
    max_rounds = 20
    rounds_played = 0

    for rnd in range(1, max_rounds + 1):
        rounds_played = rnd
        living_actors = [u for u in (player_units + enemy_units) if u.hp > 0]
        living_actors.sort(key=lambda u: u.spd + random.randint(0, 6), reverse=True)

        for actor in living_actors:
            if actor.hp <= 0:
                continue

            opponents = [u for u in (enemy_units if actor.side == "player" else player_units) if u.hp > 0]
            if not opponents:
                break

            # Target lowest HP opponent slightly more often for tactical feel
            opponents.sort(key=lambda u: u.hp)
            target = opponents[0] if random.random() < 0.65 else random.choice(opponents)

            actor.turns_taken += 1
            is_ability = (actor.turns_taken % 2 == 0)

            raw = actor.atk * (actor.ability_mult if is_ability else 1.05) - target.defn * 0.45
            variance = random.uniform(0.92, 1.08)
            dmg = max(8, int(raw * variance))

            crit_chance = 0.10 + min(0.15, actor.spd / 400.0)
            is_crit = random.random() < crit_chance
            if is_crit:
                dmg = int(dmg * 1.45)

            target.hp = max(0, target.hp - dmg)

            action_label = f"{actor.ability_name} qo‘lladi" if is_ability else "hujum qildi"
            crit_tag = " KRITIK!" if is_crit else ""
            msg = f"{actor.name} {action_label}: {target.name} — {dmg} zarar!{crit_tag}"

            events.append(
                {
                    "round": rnd,
                    "actor_side": actor.side,
                    "actor_name": actor.name,
                    "target_side": target.side,
                    "target_name": target.name,
                    "damage": dmg,
                    "is_crit": is_crit,
                    "is_ability": is_ability,
                    "ability_name": actor.ability_name if is_ability else None,
                    "target_hp_after": target.hp,
                    "target_max_hp": target.max_hp,
                    "message": msg,
                }
            )

            if not any(u.hp > 0 for u in enemy_units) or not any(u.hp > 0 for u in player_units):
                break

        if not any(u.hp > 0 for u in enemy_units) or not any(u.hp > 0 for u in player_units):
            break

    won = any(u.hp > 0 for u in player_units) and not any(u.hp > 0 for u in enemy_units)
    if won:
        coins_earned = tier["reward_coins"]
        xp_earned = tier["reward_xp"]
    else:
        coins_earned = 5
        xp_earned = 10

    return {
        "won": won,
        "tier_name": tier["name"],
        "rounds": rounds_played,
        "coins_earned": coins_earned,
        "xp_earned": xp_earned,
        "player_units": initial_player_snapshot,
        "enemy_units": initial_enemy_snapshot,
        "events": events,
    }


def simulate_duel(team_a: list, team_b: list) -> tuple[bool, int]:
    """PvP jang. (a_yutdimi, raundlar) qaytaradi."""
    a = [build_player_unit(s, c, h) for s, c, h in team_a]
    b = [build_player_unit(s, c, h) for s, c, h in team_b]
    for u in b:
        u.side = "enemy"

    rnd = 0
    for rnd in range(1, 21):
        actors = [u for u in a + b if u.hp > 0]
        actors.sort(key=lambda u: u.spd + random.randint(0, 6), reverse=True)
        for actor in actors:
            if actor.hp <= 0:
                continue
            foes = [u for u in (b if actor.side == "player" else a) if u.hp > 0]
            if not foes:
                break
            foes.sort(key=lambda u: u.hp)
            target = foes[0] if random.random() < 0.65 else random.choice(foes)
            actor.turns_taken += 1
            mult = actor.ability_mult if actor.turns_taken % 2 == 0 else 1.05
            dmg = max(8, int((actor.atk * mult - target.defn * 0.45) * random.uniform(0.92, 1.08)))
            if random.random() < 0.10 + min(0.15, actor.spd / 400.0):
                dmg = int(dmg * 1.45)
            target.hp = max(0, target.hp - dmg)
        if not any(u.hp > 0 for u in a) or not any(u.hp > 0 for u in b):
            break

    def left(team):
        return sum(u.hp for u in team) / sum(u.max_hp for u in team)

    la, lb = left(a), left(b)
    a_won = la > lb if la != lb else random.random() < 0.5
    return a_won, rnd
