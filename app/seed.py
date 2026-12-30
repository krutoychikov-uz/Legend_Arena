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

# Soyalar vodiysi: qolgan 5 qahramon
HERO_CATALOG += [
    {'code': 'mist_child', 'name': 'Tuman', 'title': 'Tuman bolasi', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Tuman pardasi', 'ability_desc': 'Tuman ichidan bexosdan uradi: 1.35x zarar.', 'accent_color': '#94a3b8', 'lore': 'Vodiy tumanida adashganlarni yo‘lga boshlaydi.'},
    {'code': 'raven_herald', 'name': 'Korva', 'title': 'Qarg‘a elchisi', 'element': 'Void', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Qora pat', 'ability_desc': 'O‘tkir qora patlar yog‘iladi: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Qarg‘alar orqali tun xabarlarini yetkazadi.'},
    {'code': 'root_keeper', 'name': 'Dravo', 'title': 'Qabr qo‘riqchisi', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Tosh qo‘l', 'ability_desc': 'Yerdan tosh musht chiqadi: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Qadimiy darvozani asrlar davomida qo‘riqlaydi.'},
    {'code': 'moon_hunter', 'name': 'Lunara', 'title': 'Oy ovchisi', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 44, 'base_defense': 28, 'base_speed': 44, 'ability_name': 'Hilol o‘qi', 'ability_desc': 'Oy nuridan yasalgan o‘q: 1.45x zarar.', 'accent_color': '#c4b5fd', 'lore': 'Faqat oysiz kechalarda ovga chiqadi.'},
    {'code': 'night_knight', 'name': 'Morven', 'title': 'Tun ritsari', 'element': 'Void', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 52, 'base_defense': 52, 'base_speed': 38, 'ability_name': 'Tun qalqoni', 'ability_desc': 'Soya qilichining og‘ir zarbasi: 1.55x zarar.', 'accent_color': '#7c3aed', 'lore': 'Hukmdorga qarshi chiqqan yagona ritsar.'},
]

STARTER_HERO_CODES = ["spark_cadet", "iron_sentinel", "pulse_scout"]


HERO_CATALOG += [
    {'code': 'frost_pup', 'name': 'Aron', 'title': 'Qirov bolasi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Muz uchquni', 'ability_desc': 'Mayda muz parchalari yog‘iladi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Kaftida hech qachon erimaydigan uchqun asraydi.'},
    {'code': 'snow_guard', 'name': 'Ulva', 'title': 'Qorli bo‘ri qo‘riqchisi', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Muzlagan yer', 'ability_desc': 'Yerdan tosh va muz tishlari otiladi: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Bo‘rilar tilini tushunadigan dovon soqchisi.'},
    {'code': 'ice_runner', 'name': 'Niko', 'title': 'Qor shamoli', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Izsiz qadam', 'ability_desc': 'Shamoldek ko‘rinmay uriladi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Qor ustida iz qoldirmay yuguradi.'},
    {'code': 'glacier_monk', 'name': 'Sora', 'title': 'Muzlik rohibi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Sokin ayoz', 'ability_desc': 'Kaft zarbi raqibni muzlatadi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Sukunat bilan suvni bir zumda muzga aylantiradi.'},
    {'code': 'aurora_mage', 'name': 'Elin', 'title': 'Shafaq sehrgari', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Qutb shu’lasi', 'ability_desc': 'Rangli nur pardasi kuydiradi: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Qutb yog‘dusidan afsun to‘qiydi.'},
    {'code': 'blizzard_fang', 'name': 'Varg', 'title': 'Bo‘ron tishi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Yirtqich bo‘ron', 'ability_desc': 'Muz bo‘risi bo‘lib tashlanadi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Qor bo‘ronida bo‘ri qiyofasiga kiradi.'},
    {'code': 'frost_oracle', 'name': 'Mira', 'title': 'Muz folbini', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Muzdagi taqdir', 'ability_desc': 'Oldindan ko‘rilgan zaif nuqtaga uradi: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Muz ko‘zgusida kelajakni ko‘radi.'},
    {'code': 'ice_colossus', 'name': 'Borin', 'title': 'Muz pahlavoni', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Tog‘ qulashi', 'ability_desc': 'Ulkan muz-tosh musht tushiradi: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Muzlikdan uyg‘ongan qadimiy dev.'},
    {'code': 'winter_queen', 'name': 'Isolde', 'title': 'Qish xonimi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Billur tikanlar', 'ability_desc': 'Billur tikanlar raqibni o‘raydi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Nigohi bog‘larni qirovga burkaydi.'},
    {'code': 'eternal_frost', 'name': 'Eira', 'title': 'Abadiy qirov malikasi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Muz nafasi', 'ability_desc': 'Nafasi muz nayzalariga aylanadi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Saltanatni abadiy qishda asraydigan malika.'},
    {'code': 'ember_kid', 'name': 'Zafar', 'title': 'Cho‘g‘ bolasi', 'element': 'Pyro', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Uchqun otish', 'ability_desc': 'Qaynoq cho‘g‘lar otadi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Cho‘ntagida tirik olov olib yuradi.'},
    {'code': 'sand_scout', 'name': 'Lina', 'title': 'Qum izquvari', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Qum girdobi', 'ability_desc': 'Qum quyuni bilan uradi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Shamoldan dushman xabarini eshitadi.'},
    {'code': 'dune_guard', 'name': 'Temur', 'title': 'Barxan soqchisi', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Qum qalqoni', 'ability_desc': 'Qum devori raqib ustiga qulaydi: 1.35x zarar.', 'accent_color': '#a8a29e', 'lore': 'Barxanlarni irodasi bilan ko‘taradi.'},
    {'code': 'flame_dancer', 'name': 'Sahar', 'title': 'Alanga raqqosasi', 'element': 'Pyro', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Olov raqsi', 'ability_desc': 'Aylanma alanga halqasi kuydiradi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Raqsidagi har qadam olov gulini ochadi.'},
    {'code': 'sun_hunter', 'name': 'Arslon', 'title': 'Quyosh ovchisi', 'element': 'Solar', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Sher na’rasi', 'ability_desc': 'Quyosh sheri shaklida tashlanadi: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Tushda kuchi ikki sherga teng ovchi.'},
    {'code': 'lava_smith', 'name': 'Doran', 'title': 'Lava temirchisi', 'element': 'Pyro', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Erigan bolg‘a', 'ability_desc': 'Lava bolg‘asi bilan uradi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Vulqon yuragida qurol yasaydi.'},
    {'code': 'mirage_thief', 'name': 'Zara', 'title': 'Sarob o‘g‘risi', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Soxta aks', 'ability_desc': 'Saroblar orasidan kutilmagan zarba beradi: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Bir vaqtda uch joyda ko‘rina oladi.'},
    {'code': 'inferno_beast', 'name': 'Gorak', 'title': 'Do‘zax maxluqi', 'element': 'Pyro', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Vulqon g‘azabi', 'ability_desc': 'Yerni yorib olov otadi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Terisi ostida lava oqadi.'},
    {'code': 'phoenix_maiden', 'name': 'Humo', 'title': 'Semurg‘ qizi', 'element': 'Solar', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Qaqnus qanoti', 'ability_desc': 'Olov qanotlari bilan yoppa uradi: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Baxt qushi Humoning nurini tashiydi.'},
    {'code': 'desert_emperor', 'name': 'Azar', 'title': 'Cho‘l hukmdori', 'element': 'Pyro', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Quyosh toji', 'ability_desc': 'Ikkinchi quyoshni raqib ustiga tushiradi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'Bir so‘zi bilan qumni olovga aylantiradi.'},
    {'code': 'cloud_page', 'name': 'Pip', 'title': 'Bulut xizmatkori', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Bulut sakrashi', 'ability_desc': 'Bulutdan sakrab uriladi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Kichik bulutni minib yuradi.'},
    {'code': 'wind_sentry', 'name': 'Hale', 'title': 'Shamol soqchisi', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Havo tig‘i', 'ability_desc': 'Ko‘rinmas shamol tig‘i kesadi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Qal’a darvozasini bo‘ronlar bilan qo‘riqlaydi.'},
    {'code': 'spark_glider', 'name': 'Zuko', 'title': 'Chaqmoq uchuvchisi', 'element': 'Volt', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Elektr parvozi', 'ability_desc': 'Zaryadlangan qanot bilan uriladi: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Momaqaldiroq bulutlari orasida parvoz qiladi.'},
    {'code': 'storm_dancer', 'name': 'Aria', 'title': 'Bo‘ron raqqosasi', 'element': 'Volt', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Yashin kuyi', 'ability_desc': 'Qo‘shig‘i yashin chaqiradi: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Ovozi osmonni gumburlatadi.'},
    {'code': 'light_keeper', 'name': 'Lumen', 'title': 'Nur posboni', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Yetti rang', 'ability_desc': 'Prizma nuri teshib o‘tadi: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'So‘nmas fonus sirini saqlaydi.'},
    {'code': 'thunder_lancer', 'name': 'Bront', 'title': 'Momaqaldiroq nayzadori', 'element': 'Volt', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Yashin nayza', 'ability_desc': 'Yashinni nayza qilib otadi: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Chaqmoqni qo‘lda ushlay oladi.'},
    {'code': 'halo_archer', 'name': 'Celia', 'title': 'Hola kamonchisi', 'element': 'Solar', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Nur o‘qi', 'ability_desc': 'Adashmas nur o‘qini otadi: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Kamoni quyosh halqasidan yasalgan.'},
    {'code': 'sky_warden', 'name': 'Orion', 'title': 'Yulduz qo‘riqchisi', 'element': 'Prism', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Burj zarbi', 'ability_desc': 'Yulduz turkumi kuchi bilan uradi: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Yulduzlardan yo‘l va kuch oladi.'},
    {'code': 'tempest_lord', 'name': 'Kairo', 'title': 'To‘fon lordi', 'element': 'Aero', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Quyun hukmi', 'ability_desc': 'Ulkan quyun raqibni yutadi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Kayfiyati o‘zgarsa, ob-havo o‘zgaradi.'},
    {'code': 'heaven_sovereign', 'name': 'Seraph', 'title': 'Samo hukmdori', 'element': 'Solar', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Olti qanot', 'ability_desc': 'Osmondan muqaddas nur yog‘diradi: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Osmon qal’asini qanotlari nuri bilan ushlab turadi.'},
]


HERO_CATALOG += [
    {'code': 'moss_sprite', 'name': 'Momo', 'title': 'Yosunli parichoq', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Yosun to‘ri', 'ability_desc': 'Yosun iplari bilan o‘rab uradi: 1.35x zarar.', 'accent_color': '#a3e635', 'lore': 'Qadimiy toshlar ustida uxlaydi.'},
    {'code': 'leaf_scout', 'name': 'Faelin', 'title': 'Barg izquvari', 'element': 'Aero', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Barg bo‘roni', 'ability_desc': 'O‘tkir barglar yog‘diradi: 1.35x zarar.', 'accent_color': '#34d399', 'lore': 'Daraxtdan daraxtga sas chiqarmay o‘tadi.'},
    {'code': 'firefly_fairy', 'name': 'Lili', 'title': 'Yaltiroq qo‘ng‘iz parisi', 'element': 'Volt', 'role': 'Striker', 'rarity': 1, 'base_attack': 26, 'base_defense': 22, 'base_speed': 24, 'ability_name': 'Tungi chaqnash', 'ability_desc': 'Ko‘zni qamashtiruvchi uchqun sochadi: 1.35x zarar.', 'accent_color': '#facc15', 'lore': 'Fonari bilan adashganlarga yo‘l ko‘rsatadi.'},
    {'code': 'dew_healer', 'name': 'Nerin', 'title': 'Shudring parisi', 'element': 'Cryo', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Muz shudring', 'ability_desc': 'Shudring tomchilari muz o‘qqa aylanadi: 1.35x zarar.', 'accent_color': '#7dd3fc', 'lore': 'Har tongda gullarni uyg‘otadi.'},
    {'code': 'thorn_archer', 'name': 'Sylas', 'title': 'Tikan kamonchisi', 'element': 'Geo', 'role': 'Striker', 'rarity': 2, 'base_attack': 36, 'base_defense': 30, 'base_speed': 30, 'ability_name': 'Tikanli o‘q', 'ability_desc': 'Ildiz otadigan o‘q uzadi: 1.35x zarar.', 'accent_color': '#a3e635', 'lore': 'Bitta o‘qi bilan butun butani o‘stiradi.'},
    {'code': 'ember_bloom', 'name': 'Ruhsora', 'title': 'Olovgul parisi', 'element': 'Pyro', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Olov gulbargi', 'ability_desc': 'Yonuvchi gulbarglar girdobi: 1.35x zarar.', 'accent_color': '#fb7185', 'lore': 'U raqsga tushsa, qizil gullar ochiladi.'},
    {'code': 'moon_dancer', 'name': 'Ithil', 'title': 'Oy raqqosi', 'element': 'Void', 'role': 'Striker', 'rarity': 3, 'base_attack': 48, 'base_defense': 38, 'base_speed': 38, 'ability_name': 'Oy soyasi', 'ability_desc': 'Soyadan chiqib kutilmagan zarba beradi: 1.35x zarar.', 'accent_color': '#a78bfa', 'lore': 'Faqat oy nurida ko‘rinadi.'},
    {'code': 'stag_knight', 'name': 'Eldan', 'title': 'Kiyik ritsari', 'element': 'Geo', 'role': 'Vanguard', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Shox zarbi', 'ability_desc': 'Muqaddas kiyik kuchi bilan yoradi: 1.35x zarar.', 'accent_color': '#a3e635', 'lore': 'O‘rmon darvozasining sodiq qo‘riqchisi.'},
    {'code': 'crystal_seer', 'name': 'Aelwen', 'title': 'Billur bashoratchi', 'element': 'Prism', 'role': 'Striker', 'rarity': 4, 'base_attack': 62, 'base_defense': 50, 'base_speed': 46, 'ability_name': 'Kamalak nuri', 'ability_desc': 'Billurdan o‘tgan nur bilan uradi: 1.35x zarar.', 'accent_color': '#e879f9', 'lore': 'Barglar shivirida kelajakni eshitadi.'},
    {'code': 'forest_queen', 'name': 'Elaria', 'title': 'O‘rmon malikasi', 'element': 'Solar', 'role': 'Striker', 'rarity': 5, 'base_attack': 80, 'base_defense': 64, 'base_speed': 58, 'ability_name': 'Hayot daraxti', 'ability_desc': 'Ulug‘ daraxt nurini yog‘diradi: 1.35x zarar.', 'accent_color': '#fbbf24', 'lore': 'Abadiy O‘rmonning yuragi u bilan uradi.'},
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
        for key in ("name", "title", "ability_name", "ability_desc", "lore"):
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
