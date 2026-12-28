from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Hero, PlayerCard, TeamSlot

HERO_CATALOG: list[dict] = [
    # 1-Star Common (Starters)
    {
        "code": "spark_cadet",
        "name": "Kael",
        "title": "Uchqun kursanti",
        "element": "Volt",
        "role": "Striker",
        "rarity": 1,
        "base_attack": 28,
        "base_defense": 16,
        "base_speed": 30,
        "ability_name": "Arc Pulse",
        "ability_desc": "Tezkor elektr to‘lqini: 1.35x zarar.",
        "accent_color": "#38bdf8",
        "lore": "Neo-Aetheris akademiyasining juft impulsli qo‘lqopli qo‘rqmas iqtidori.",
    },
    {
        "code": "iron_sentinel",
        "name": "Bora",
        "title": "Temir posbon",
        "element": "Geo",
        "role": "Vanguard",
        "rarity": 1,
        "base_attack": 20,
        "base_defense": 32,
        "base_speed": 18,
        "ability_name": "Bastion Slam",
        "ability_desc": "Zirhli zarba: 1.35x zarar.",
        "accent_color": "#94a3b8",
        "lore": "7-sektorda yasalgan qalqonli oldingi saf himoyachisi.",
    },
    {
        "code": "pulse_scout",
        "name": "Rin",
        "title": "Impuls razvedkachisi",
        "element": "Aero",
        "role": "Tactician",
        "rarity": 1,
        "base_attack": 24,
        "base_defense": 18,
        "base_speed": 34,
        "ability_name": "Sonic Dash",
        "ability_desc": "Tovushdan tez zarba: 1.35x zarar.",
        "accent_color": "#2dd4bf",
        "lore": "Tutuvchi dronlardan ham tez yuguradigan razvedkachi.",
    },
    # 2-Star Uncommon
    {
        "code": "volt_striker",
        "name": "Ren",
        "title": "Elektr zarbdor",
        "element": "Volt",
        "role": "Striker",
        "rarity": 2,
        "base_attack": 36,
        "base_defense": 22,
        "base_speed": 35,
        "ability_name": "Thunder Kick",
        "ability_desc": "Elektrli havo tepkisi: 1.4x zarar.",
        "accent_color": "#0ea5e9",
        "lore": "Aether hujayralari bilan kuchaytirilgan ko‘cha poygalari chempioni.",
    },
    {
        "code": "aegis_knight",
        "name": "Taro",
        "title": "Qalqon ritsari",
        "element": "Prism",
        "role": "Vanguard",
        "rarity": 2,
        "base_attack": 26,
        "base_defense": 40,
        "base_speed": 24,
        "ability_name": "Prism Bulwark",
        "ability_desc": "Nur nayzasi zarbasi: 1.4x zarar.",
        "accent_color": "#818cf8",
        "lore": "Spire tashqi energiya yo‘llarining qasamyod qilgan himoyachisi.",
    },
    {
        "code": "gale_archer",
        "name": "Yuna",
        "title": "Bo‘ron kamonchisi",
        "element": "Aero",
        "role": "Ranger",
        "rarity": 2,
        "base_attack": 34,
        "base_defense": 21,
        "base_speed": 38,
        "ability_name": "Tempest Volley",
        "ability_desc": "Shamol-nur o‘qlari: 1.4x zarar.",
        "accent_color": "#34d399",
        "lore": "O‘qlari havo oqimida egiladigan balandlik mergani.",
    },
    # 3-Star Rare
    {
        "code": "plasma_ronin",
        "name": "Kenji",
        "title": "Plazma ronini",
        "element": "Pyro",
        "role": "Striker",
        "rarity": 3,
        "base_attack": 46,
        "base_defense": 28,
        "base_speed": 42,
        "ability_name": "Crimson Flash",
        "ability_desc": "Qizigan plazma qilichi: 1.45x zarar.",
        "accent_color": "#fb7185",
        "lore": "Isyonkor sun’iy intellekt to‘dalarini izlovchi daydi kiber qilichboz.",
    },
    {
        "code": "cryo_valkyrie",
        "name": "Freya",
        "title": "Muz valkiriyasi",
        "element": "Cryo",
        "role": "Vanguard",
        "rarity": 3,
        "base_attack": 36,
        "base_defense": 44,
        "base_speed": 34,
        "ability_name": "Glacier Nova",
        "ability_desc": "Muz kristallari zarbasi: 1.45x zarar.",
        "accent_color": "#67e8f9",
        "lore": "Arktika orbital gvardiyasining sovuqqon qo‘mondoni.",
    },
    {
        "code": "shadow_weaver",
        "name": "Nyx",
        "title": "Soya to‘quvchi",
        "element": "Void",
        "role": "Assassin",
        "rarity": 3,
        "base_attack": 44,
        "base_defense": 24,
        "base_speed": 48,
        "ability_name": "Phantom Edge",
        "ability_desc": "Boshqa o‘lchamdan zarba: 1.45x zarar.",
        "accent_color": "#a855f7",
        "lore": "Plashi atrofida nurni egadigan yashirinish ustasi.",
    },
    {
        "code": "solar_lancer",
        "name": "Solis",
        "title": "Quyosh nayzadori",
        "element": "Solar",
        "role": "Striker",
        "rarity": 3,
        "base_attack": 43,
        "base_defense": 33,
        "base_speed": 38,
        "ability_name": "Helios Spear",
        "ability_desc": "Zirhni teshuvchi plazma: 1.45x zarar.",
        "accent_color": "#fbbf24",
        "lore": "Orbital quyosh panellaridan quvvatlanadigan nayza sohibi.",
    },
    # 4-Star Epic
    {
        "code": "chrono_blade",
        "name": "Raiden",
        "title": "Vaqt tig‘i",
        "element": "Volt",
        "role": "Assassin",
        "rarity": 4,
        "base_attack": 56,
        "base_defense": 34,
        "base_speed": 54,
        "ability_name": "Temporal Sever",
        "ability_desc": "Ko‘z ilg‘amas kesish: 1.55x zarar.",
        "accent_color": "#60a5fa",
        "lore": "Tig‘i binafsha iz qoldiradigan, vaqtni sekinlatuvchi duelchi.",
    },
    {
        "code": "astral_empress",
        "name": "Lyra",
        "title": "Yulduzlar malikasi",
        "element": "Prism",
        "role": "Mage",
        "rarity": 4,
        "base_attack": 58,
        "base_defense": 36,
        "base_speed": 48,
        "ability_name": "Starlight Burst",
        "ability_desc": "Tumanlik shari portlashi: 1.55x zarar.",
        "accent_color": "#c084fc",
        "lore": "Koinot energiyasini istagancha boshqaradigan Aether Spire hukmdori.",
    },
    {
        "code": "titan_vanguard",
        "name": "Magnus",
        "title": "Titan avangardi",
        "element": "Geo",
        "role": "Vanguard",
        "rarity": 4,
        "base_attack": 44,
        "base_defense": 58,
        "base_speed": 36,
        "ability_name": "Orbital Impact",
        "ability_desc": "Gravitatsion musht: 1.55x zarar.",
        "accent_color": "#f59e0b",
        "lore": "Qulayotgan osma ko‘prikni yolg‘iz ushlab qolgan yengilmas qahramon.",
    },
    # 5-Star Legendary
    {
        "code": "celestial_nova",
        "name": "Akira",
        "title": "Samoviy nova",
        "element": "Solar",
        "role": "Legend",
        "rarity": 5,
        "base_attack": 68,
        "base_defense": 46,
        "base_speed": 60,
        "ability_name": "Supernova Ascension",
        "ability_desc": "Sof Aether yulduz nuri: 1.65x zarar.",
        "accent_color": "#facc15",
        "lore": "Qanotlari tungi osmonni yoritadigan Neo-Aetheris afsonasi.",
    },
    {
        "code": "void_sovereign",
        "name": "Vaelor",
        "title": "Bo‘shliq hukmdori",
        "element": "Void",
        "role": "Legend",
        "rarity": 5,
        "base_attack": 70,
        "base_defense": 44,
        "base_speed": 62,
        "ability_name": "Eclipse Singularity",
        "ability_desc": "Raqib atrofida gravitatsiya qulashi: 1.65x zarar.",
        "accent_color": "#9333ea",
        "lore": "Yoriq ortidan qorong‘i materiya tig‘larini boshqaruvchi sirli qo‘riqchi.",
    },
]

STARTER_HERO_CODES = ["spark_cadet", "iron_sentinel", "pulse_scout"]


HERO_CATALOG += [
    {'code': 'frost_pup', 'name': 'Aron', 'title': 'Muz saltanati qahramoni', 'element': 'Cryo', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Cryo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'snow_guard', 'name': 'Ulva', 'title': 'Muz saltanati qahramoni', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Geo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'ice_runner', 'name': 'Niko', 'title': 'Muz saltanati qahramoni', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Aero Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'glacier_monk', 'name': 'Sora', 'title': 'Muz saltanati qahramoni', 'element': 'Cryo', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Cryo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'aurora_mage', 'name': 'Elin', 'title': 'Muz saltanati qahramoni', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Prism Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'blizzard_fang', 'name': 'Varg', 'title': 'Muz saltanati qahramoni', 'element': 'Cryo', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Cryo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'frost_oracle', 'name': 'Mira', 'title': 'Muz saltanati qahramoni', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Void Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'ice_colossus', 'name': 'Borin', 'title': 'Muz saltanati qahramoni', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Geo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'winter_queen', 'name': 'Isolde', 'title': 'Muz saltanati qahramoni', 'element': 'Cryo', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Cryo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'eternal_frost', 'name': 'Skadi', 'title': 'Muz saltanati qahramoni', 'element': 'Cryo', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Cryo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Muz saltanati himoyachisi.'},
    {'code': 'ember_kid', 'name': 'Zafar', 'title': 'Olov cho‘li qahramoni', 'element': 'Pyro', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Pyro Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'sand_scout', 'name': 'Lina', 'title': 'Olov cho‘li qahramoni', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Aero Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'dune_guard', 'name': 'Temur', 'title': 'Olov cho‘li qahramoni', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Geo Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'flame_dancer', 'name': 'Sahar', 'title': 'Olov cho‘li qahramoni', 'element': 'Pyro', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Pyro Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'sun_hunter', 'name': 'Arslon', 'title': 'Olov cho‘li qahramoni', 'element': 'Solar', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Solar Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'lava_smith', 'name': 'Doran', 'title': 'Olov cho‘li qahramoni', 'element': 'Pyro', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Pyro Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'mirage_thief', 'name': 'Zara', 'title': 'Olov cho‘li qahramoni', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Void Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'inferno_beast', 'name': 'Gorak', 'title': 'Olov cho‘li qahramoni', 'element': 'Pyro', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Pyro Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'phoenix_maiden', 'name': 'Humo', 'title': 'Olov cho‘li qahramoni', 'element': 'Solar', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Solar Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'desert_emperor', 'name': 'Azar', 'title': 'Olov cho‘li qahramoni', 'element': 'Pyro', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Pyro Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Olov cho‘li himoyachisi.'},
    {'code': 'cloud_page', 'name': 'Pip', 'title': 'Osmon qal’asi qahramoni', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Aero Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'wind_sentry', 'name': 'Hale', 'title': 'Osmon qal’asi qahramoni', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Aero Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'spark_glider', 'name': 'Zuko', 'title': 'Osmon qal’asi qahramoni', 'element': 'Volt', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Volt Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'storm_dancer', 'name': 'Aria', 'title': 'Osmon qal’asi qahramoni', 'element': 'Volt', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Volt Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'light_keeper', 'name': 'Lumen', 'title': 'Osmon qal’asi qahramoni', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Prism Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'thunder_lancer', 'name': 'Bront', 'title': 'Osmon qal’asi qahramoni', 'element': 'Volt', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Volt Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'halo_archer', 'name': 'Celia', 'title': 'Osmon qal’asi qahramoni', 'element': 'Solar', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Solar Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'sky_warden', 'name': 'Orion', 'title': 'Osmon qal’asi qahramoni', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Prism Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'tempest_lord', 'name': 'Kairo', 'title': 'Osmon qal’asi qahramoni', 'element': 'Aero', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Aero Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Osmon qal’asi himoyachisi.'},
    {'code': 'heaven_sovereign', 'name': 'Seraph', 'title': 'Osmon qal’asi qahramoni', 'element': 'Solar', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Solar Strike', 'ability_desc': 'Kuchli zarba: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Osmon qal’asi himoyachisi.'},
]


async def seed_heroes(db: AsyncSession) -> None:
    existing = await db.execute(select(Hero.code))
    existing_codes = set(existing.scalars().all())

    added = False
    for data in HERO_CATALOG:
        if data["code"] not in existing_codes:
            db.add(Hero(**data))
            added = True

    rows = await db.execute(select(Hero))
    catalog = {d["code"]: d for d in HERO_CATALOG}
    for hero in rows.scalars().all():
        data = catalog.get(hero.code, {})
        for key in ("title", "ability_desc", "lore"):
            if key in data and getattr(hero, key) != data[key]:
                setattr(hero, key, data[key])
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
