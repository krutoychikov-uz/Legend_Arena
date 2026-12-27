from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Hero, PlayerCard, TeamSlot

HERO_CATALOG: list[dict] = [
    # 1-Star Common (Starters)
    {
        "code": "spark_cadet",
        "name": "Kael",
        "title": "Spark Cadet",
        "element": "Volt",
        "role": "Striker",
        "rarity": 1,
        "base_attack": 28,
        "base_defense": 16,
        "base_speed": 30,
        "ability_name": "Arc Pulse",
        "ability_desc": "Channels a rapid kinetic volt surge for 1.35x damage.",
        "accent_color": "#38bdf8",
        "lore": "A fearless Neo-Aetheris academy prodigy wielding twin pulse gauntlets.",
    },
    {
        "code": "iron_sentinel",
        "name": "Bora",
        "title": "Iron Sentinel",
        "element": "Geo",
        "role": "Vanguard",
        "rarity": 1,
        "base_attack": 20,
        "base_defense": 32,
        "base_speed": 18,
        "ability_name": "Bastion Slam",
        "ability_desc": "Crushes the target with fortified plates for 1.35x damage.",
        "accent_color": "#94a3b8",
        "lore": "Frontline defender armed with reactive alloy shields forged in Sector 7.",
    },
    {
        "code": "pulse_scout",
        "name": "Rin",
        "title": "Pulse Scout",
        "element": "Aero",
        "role": "Tactician",
        "rarity": 1,
        "base_attack": 24,
        "base_defense": 18,
        "base_speed": 34,
        "ability_name": "Sonic Dash",
        "ability_desc": "Strikes at supersonic velocity for 1.35x damage.",
        "accent_color": "#2dd4bf",
        "lore": "Reconnaissance runner capable of outpacing interceptor drones.",
    },
    # 2-Star Uncommon
    {
        "code": "volt_striker",
        "name": "Ren",
        "title": "Volt Striker",
        "element": "Volt",
        "role": "Striker",
        "rarity": 2,
        "base_attack": 36,
        "base_defense": 22,
        "base_speed": 35,
        "ability_name": "Thunder Kick",
        "ability_desc": "Unleashes an electrified aerial kick for 1.4x damage.",
        "accent_color": "#0ea5e9",
        "lore": "Street-circuit champion infused with hyper-conductive Aether cells.",
    },
    {
        "code": "aegis_knight",
        "name": "Taro",
        "title": "Aegis Knight",
        "element": "Prism",
        "role": "Vanguard",
        "rarity": 2,
        "base_attack": 26,
        "base_defense": 40,
        "base_speed": 24,
        "ability_name": "Prism Bulwark",
        "ability_desc": "Projects a hard-light lance strike for 1.4x damage.",
        "accent_color": "#818cf8",
        "lore": "Sworn protector of the Spire's outer energy conduits.",
    },
    {
        "code": "gale_archer",
        "name": "Yuna",
        "title": "Gale Archer",
        "element": "Aero",
        "role": "Ranger",
        "rarity": 2,
        "base_attack": 34,
        "base_defense": 21,
        "base_speed": 38,
        "ability_name": "Tempest Volley",
        "ability_desc": "Fires converged wind-photon arrows for 1.4x damage.",
        "accent_color": "#34d399",
        "lore": "High-altitude marksman whose arrows bend along atmospheric currents.",
    },
    # 3-Star Rare
    {
        "code": "plasma_ronin",
        "name": "Kenji",
        "title": "Plasma Ronin",
        "element": "Pyro",
        "role": "Striker",
        "rarity": 3,
        "base_attack": 46,
        "base_defense": 28,
        "base_speed": 42,
        "ability_name": "Crimson Flash",
        "ability_desc": "Draws a superheated plasma katana for 1.45x damage.",
        "accent_color": "#fb7185",
        "lore": "Wandering cyber-swordsman searching for rogue AI syndicates.",
    },
    {
        "code": "cryo_valkyrie",
        "name": "Freya",
        "title": "Cryo Valkyrie",
        "element": "Cryo",
        "role": "Vanguard",
        "rarity": 3,
        "base_attack": 36,
        "base_defense": 44,
        "base_speed": 34,
        "ability_name": "Glacier Nova",
        "ability_desc": "Shatters cryo-crystals on impact for 1.45x damage.",
        "accent_color": "#67e8f9",
        "lore": "Commander of the Arctic Orbital Guard, calm under absolute zero.",
    },
    {
        "code": "shadow_weaver",
        "name": "Nyx",
        "title": "Shadow Weaver",
        "element": "Void",
        "role": "Assassin",
        "rarity": 3,
        "base_attack": 44,
        "base_defense": 24,
        "base_speed": 48,
        "ability_name": "Phantom Edge",
        "ability_desc": "Strikes from dimensional slipspace for 1.45x damage.",
        "accent_color": "#a855f7",
        "lore": "Master of stealth tech who bends light around her cloak.",
    },
    {
        "code": "solar_lancer",
        "name": "Solis",
        "title": "Solar Lancer",
        "element": "Solar",
        "role": "Striker",
        "rarity": 3,
        "base_attack": 43,
        "base_defense": 33,
        "base_speed": 38,
        "ability_name": "Helios Spear",
        "ability_desc": "Pierces armor with star-forged plasma for 1.45x damage.",
        "accent_color": "#fbbf24",
        "lore": "Bearer of a miniature fusion spear powered by orbital solar arrays.",
    },
    # 4-Star Epic
    {
        "code": "chrono_blade",
        "name": "Raiden",
        "title": "Chrono Blade",
        "element": "Volt",
        "role": "Assassin",
        "rarity": 4,
        "base_attack": 56,
        "base_defense": 34,
        "base_speed": 54,
        "ability_name": "Temporal Sever",
        "ability_desc": "Cuts between milliseconds for 1.55x damage.",
        "accent_color": "#60a5fa",
        "lore": "Experimental time-dilated duelist whose blade leaves violet afterimages.",
    },
    {
        "code": "astral_empress",
        "name": "Lyra",
        "title": "Astral Empress",
        "element": "Prism",
        "role": "Mage",
        "rarity": 4,
        "base_attack": 58,
        "base_defense": 36,
        "base_speed": 48,
        "ability_name": "Starlight Burst",
        "ability_desc": "Detonates a condensed nebula orb for 1.55x damage.",
        "accent_color": "#c084fc",
        "lore": "Sovereign conduit of the Aether Spire, weaving cosmic energy at will.",
    },
    {
        "code": "titan_vanguard",
        "name": "Magnus",
        "title": "Titan Vanguard",
        "element": "Geo",
        "role": "Vanguard",
        "rarity": 4,
        "base_attack": 44,
        "base_defense": 58,
        "base_speed": 36,
        "ability_name": "Orbital Impact",
        "ability_desc": "Slams gravitational gauntlets for 1.55x damage.",
        "accent_color": "#f59e0b",
        "lore": "Unbreakable mech-suited hero who once held a falling sky-bridge single-handedly.",
    },
    # 5-Star Legendary
    {
        "code": "celestial_nova",
        "name": "Akira",
        "title": "Celestial Nova",
        "element": "Solar",
        "role": "Legend",
        "rarity": 5,
        "base_attack": 68,
        "base_defense": 46,
        "base_speed": 60,
        "ability_name": "Supernova Ascension",
        "ability_desc": "Unleashes pure Aether starlight for 1.65x damage.",
        "accent_color": "#facc15",
        "lore": "Mythic paragon of Neo-Aetheris whose wings ignite the night sky.",
    },
    {
        "code": "void_sovereign",
        "name": "Vaelor",
        "title": "Void Sovereign",
        "element": "Void",
        "role": "Legend",
        "rarity": 5,
        "base_attack": 70,
        "base_defense": 44,
        "base_speed": 62,
        "ability_name": "Eclipse Singularity",
        "ability_desc": "Collapses gravity around the foe for 1.65x damage.",
        "accent_color": "#9333ea",
        "lore": "Enigmatic guardian commanding dark-matter blades from beyond the rift.",
    },
]

STARTER_HERO_CODES = ["spark_cadet", "iron_sentinel", "pulse_scout"]


async def seed_heroes(db: AsyncSession) -> None:
    existing = await db.execute(select(Hero.code))
    existing_codes = set(existing.scalars().all())

    added = False
    for data in HERO_CATALOG:
        if data["code"] not in existing_codes:
            db.add(Hero(**data))
            added = True

    if added:
        await db.commit()


async def grant_starter_pack(db: AsyncSession, player_id: int) -> None:
    result = await db.execute(select(Hero).where(Hero.code.in_(STARTER_HERO_CODES)))
    heroes_by_code = {h.code: h for h in result.scalars().all()}

    slot = 1
    for code in STARTER_HERO_CODES:
        hero = heroes_by_code.get(code)
        if not hero:
            continue
        card = PlayerCard(player_id=player_id, hero_id=hero.id, copies=1, card_level=1)
        db.add(card)
        await db.flush()
        db.add(TeamSlot(player_id=player_id, slot_index=slot, player_card_id=card.id))
        slot += 1
